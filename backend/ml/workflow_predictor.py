"""
LSTM Autoencoder for Workflow Risk Prediction
Learns normal workflow patterns, detects SLA risks via reconstruction error (PS2 Hackathon)
"""

import numpy as np
import pandas as pd
import os
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score

# Config
SEQUENCE_LENGTH = 10
FEATURE_DIM = 5  # task_duration_ms, stall_pct, queue_len_pct, delay_var_ms, task_volume_per_min
HIDDEN_DIM = 64
LATENT_DIM = 32
EPOCHS = 50
BATCH_SIZE = 64
LEARNING_RATE = 0.001
RISK_THRESHOLD = 0.1

class LSTMAutoencoder(nn.Module):
    def __init__(self, input_dim=FEATURE_DIM, sequence_length=SEQUENCE_LENGTH, hidden_dim=HIDDEN_DIM, latent_dim=LATENT_DIM):
        super().__init__()
        self.sequence_length = sequence_length
        self.input_dim = input_dim
        self.encoder = nn.LSTM(input_dim, hidden_dim, 2, batch_first=True, dropout=0.2)
        self.fc_latent = nn.Linear(hidden_dim, latent_dim)
        self.decoder = nn.LSTM(latent_dim, hidden_dim, 2, batch_first=True, dropout=0.2)
        self.fc_out = nn.Linear(hidden_dim, input_dim)

    def forward(self, x):
        _, (h_n, _) = self.encoder(x)
        latent = self.fc_latent(h_n[-1])
        latent_repeated = latent.unsqueeze(1).repeat(1, self.sequence_length, 1)
        decoded, _ = self.decoder(latent_repeated)
        return self.fc_out(decoded)

    def get_reconstruction_error(self, x):
        with torch.no_grad():
            reconstructed = self.forward(x)
            return torch.mean((x - reconstructed) ** 2, dim=(1, 2)).numpy()

class WorkflowPredictor:
    "Workflow risk predictor using LSTM Autoencoder - detects SLA breaches/bottlenecks"
    def __init__(self, model_path=None):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = LSTMAutoencoder().to(self.device)
        self.scaler = MinMaxScaler()
        self.threshold = RISK_THRESHOLD
        self.is_trained = False
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)

    def prepare_sequences(self, data, feature_cols):
        sequences = []
        for i in range(len(data) - SEQUENCE_LENGTH + 1):
            seq = data[feature_cols].iloc[i:i+SEQUENCE_LENGTH].values
            sequences.append(seq)
        return np.array(sequences)

    def create_sequences_from_array(self, data):
        sequences = []
        for i in range(len(data) - SEQUENCE_LENGTH + 1):
            sequences.append(data[i:i+SEQUENCE_LENGTH])
        return np.array(sequences)

    def train(self, train_data, labels=None, val_split=0.2):
        print("="*60)
        print("Training Workflow Risk Predictor")
        print("="*60)

        from process_dataset import get_feature_columns
        feature_cols = get_feature_columns()

        if labels is not None:
            normal_data = train_data[labels == 0]
        else:
            normal_data = train_data

        normalized_data = normal_data.copy()
        normalized_data[feature_cols] = self.scaler.fit_transform(normal_data[feature_cols])
        sequences = self.prepare_sequences(normalized_data, feature_cols)

        X = torch.FloatTensor(sequences).to(self.device)
        dataset = TensorDataset(X)
        train_size = int(len(dataset) * (1 - val_split))
        train_dataset, val_dataset = torch.utils.data.random_split(dataset, [train_size, len(dataset)-train_size])

        train_loader = DataLoader(train_dataset, BATCH_SIZE, shuffle=True)
        val_loader = DataLoader(val_dataset, BATCH_SIZE)

        criterion = nn.MSELoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=LEARNING_RATE)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, 'min', 0.5, 5)

        best_val_loss = float('inf')
        for epoch in range(EPOCHS):
            self.model.train()
            train_loss = 0
            for batch in train_loader:
                x = batch[0]
                reconstructed = self.model(x)
                loss = criterion(reconstructed, x)
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                optimizer.step()
                train_loss += loss.item()

            self.model.eval()
            val_loss = 0
            with torch.no_grad():
                for batch in val_loader:
                    x = batch[0]
                    reconstructed = self.model(x)
                    val_loss += criterion(reconstructed, x).item()

            val_loss /= len(val_loader)
            scheduler.step(val_loss)

            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self.best_model_state = self.model.state_dict().copy()

            if (epoch + 1) % 10 == 0:
                print(f"Epoch {epoch+1}: Train {train_loss/len(train_loader):.6f}, Val {val_loss:.6f}")

        self.model.load_state_dict(self.best_model_state)
        self._calculate_threshold(normalized_data, feature_cols)
        self.is_trained = True
        print("Training complete!")
        return self

    def _calculate_threshold(self, data, feature_cols, percentile=95):
        sequences = self.prepare_sequences(data, feature_cols)
        X = torch.FloatTensor(sequences).to(self.device)
        errors = self.model.get_reconstruction_error(X)
        self.threshold = np.percentile(errors, percentile)
        print(f"Risk threshold: {self.threshold:.6f} ({percentile}th percentile)")

    def predict_risks(self, data):
        "Predict SLA risks in workflow data"
        if not self.is_trained:
            raise ValueError("Train first!")
        from process_dataset import get_feature_columns
        feature_cols = get_feature_columns()

        if isinstance(data, pd.DataFrame):
            normalized_data = data.copy()
            normalized_data[feature_cols] = self.scaler.transform(data[feature_cols])
            sequences = self.prepare_sequences(normalized_data, feature_cols)
        else:
            normalized_data = self.scaler.transform(data)
            sequences = self.create_sequences_from_array(normalized_data)

        if len(sequences) == 0:
            return {'predictions': [], 'risk_scores': [], 'risks_count': 0}

        X = torch.FloatTensor(sequences).to(self.device)
        errors = self.model.get_reconstruction_error(X)
        predictions = (errors > self.threshold).astype(int).tolist()
        return {
            'predictions': predictions,
            'risk_scores': errors.tolist(),
            'threshold': self.threshold,
            'risks_count': sum(predictions)
        }

    def evaluate(self, test_data, test_labels):
        result = self.predict_risks(test_data)
        predictions = np.array(result['predictions'])
        aligned_labels = test_labels[SEQUENCE_LENGTH-1 : len(test_labels)]
        min_len = min(len(predictions), len(aligned_labels))
        predictions = predictions[:min_len]
        aligned_labels = aligned_labels[:min_len]

        print("\nClassification Report:")
        print(classification_report(aligned_labels, predictions, target_names=['Healthy', 'Risk']))
        print("\nConfusion Matrix:")
        print(confusion_matrix(aligned_labels, predictions))

        scores = np.array(result['risk_scores'][:min_len])
        try:
            auc = roc_auc_score(aligned_labels, scores)
            print(f"\nROC-AUC Score: {auc:.4f}")
        except:
            print("\nCould not calculate ROC-AUC")
        return result

    def save_model(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'threshold': self.threshold,
            'scaler': self.scaler,
            'config': {'feature_dim': FEATURE_DIM, 'sequence_length': SEQUENCE_LENGTH, 'hidden_dim': HIDDEN_DIM, 'latent_dim': LATENT_DIM}
        }, path)
        print(f"Model saved to {path}")

    def load_model(self, path):
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.threshold = checkpoint['threshold']
        self.scaler = checkpoint['scaler']
        self.is_trained = True
        print(f"Model loaded from {path}")

def train_model(train_path, test_path, save_path):
    from process_dataset import load_dataset
    train_df = load_dataset(train_path)
    test_df = load_dataset(test_path)
    predictor = WorkflowPredictor()
    predictor.train(train_df, train_df['label'].values)
    predictor.evaluate(test_df, test_df['label'].values)
    predictor.save_model(save_path)
    return predictor

if __name__ == '__main__':
    train_model('backend/ml/data/workflow_train.csv', 'backend/ml/data/workflow_test.csv', 'backend/ml/models/sla_risk_predictor.pth')
