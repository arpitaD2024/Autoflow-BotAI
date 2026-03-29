"""
LSTM Autoencoder for Network Anomaly Detection
This model learns normal network behavior and detects anomalies based on reconstruction error.
"""

import numpy as np
import pandas as pd
import json
import os
from datetime import datetime

# For ML training
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score

# Try to import for visualization (optional)
try:
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# Configuration
SEQUENCE_LENGTH = 10  # Number of time steps in each sequence
FEATURE_DIM = 5  # latency, loss, utilization, jitter, packets
HIDDEN_DIM = 64
LATENT_DIM = 32
EPOCHS = 50
BATCH_SIZE = 64
LEARNING_RATE = 0.001
ANOMALY_THRESHOLD = 0.1  # Reconstruction error threshold


class LSTMAutoencoder(nn.Module):
    """
    LSTM-based Autoencoder for time-series anomaly detection
    
    The encoder compresses the input sequence into a latent representation.
    The decoder reconstructs the original sequence from the latent representation.
    Anomalies have higher reconstruction errors.
    """
    
    def __init__(self, input_dim=FEATURE_DIM, sequence_length=SEQUENCE_LENGTH, 
                 hidden_dim=HIDDEN_DIM, latent_dim=LATENT_DIM):
        super(LSTMAutoencoder, self).__init__()
        
        self.sequence_length = sequence_length
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.latent_dim = latent_dim
        
        # Encoder LSTM
        self.encoder = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.2
        )
        
        # Latent space projection
        self.fc_latent = nn.Linear(hidden_dim, latent_dim)
        
        # Decoder LSTM
        self.decoder = nn.LSTM(
            input_size=latent_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.2
        )
        
        # Output projection
        self.fc_out = nn.Linear(hidden_dim, input_dim)
        
    def forward(self, x):
        # Encode
        _, (h_n, _) = self.encoder(x)
        # Use the last hidden state
        h_last = h_n[-1]
        
        # Project to latent space
        latent = self.fc_latent(h_last)
        
        # Repeat latent for each time step in sequence
        latent_repeated = latent.unsqueeze(1).repeat(1, self.sequence_length, 1)
        
        # Decode
        decoded, _ = self.decoder(latent_repeated)
        
        # Project to output
        output = self.fc_out(decoded)
        
        return output
    
    def get_reconstruction_error(self, x):
        """Calculate per-sample reconstruction error (MSE)"""
        with torch.no_grad():
            reconstructed = self.forward(x)
            # Calculate MSE for each sample
            errors = torch.mean((x - reconstructed) ** 2, dim=(1, 2))
        return errors.numpy()


class AnomalyDetector:
    """
    Complete anomaly detection system using LSTM Autoencoder
    """
    
    def __init__(self, model_path=None):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"Using device: {self.device}")
        
        self.model = LSTMAutoencoder(
            input_dim=FEATURE_DIM,
            sequence_length=SEQUENCE_LENGTH,
            hidden_dim=HIDDEN_DIM,
            latent_dim=LATENT_DIM
        ).to(self.device)
        
        self.scaler = MinMaxScaler()
        self.threshold = ANOMALY_THRESHOLD
        self.is_trained = False
        
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
    
    def prepare_sequences(self, data, feature_cols):
        """Convert raw data into sequences for LSTM training"""
        sequences = []
        
        for i in range(len(data) - SEQUENCE_LENGTH + 1):
            seq = data[feature_cols].iloc[i:i + SEQUENCE_LENGTH].values
            sequences.append(seq)
        
        return np.array(sequences)
    
    def create_sequences_from_array(self, data):
        """Create sequences from numpy array"""
        sequences = []
        
        for i in range(len(data) - SEQUENCE_LENGTH + 1):
            seq = data[i:i + SEQUENCE_LENGTH]
            sequences.append(seq)
        
        return np.array(sequences)
    
    def train(self, train_data, labels=None, val_split=0.2):
        """
        Train the anomaly detector on normal data
        
        Args:
            train_data: DataFrame with network metrics
            labels: Optional labels (0=normal, 1=anomaly)
            val_split: Validation split ratio
        """
        print("=" * 60)
        print("Training LSTM Autoencoder for Anomaly Detection")
        print("=" * 60)
        
        feature_cols = ['latency_ms', 'loss_percent', 'utilization_percent', 
                       'jitter_ms', 'packets_per_sec']
        
        # Filter to only normal data for training
        if labels is not None:
            normal_data = train_data[labels == 0]
            print(f"Training on {len(normal_data)} normal samples")
        else:
            normal_data = train_data
        
        # Normalize the data
        normalized_data = normal_data.copy()
        normalized_data[feature_cols] = self.scaler.fit_transform(normal_data[feature_cols])
        
        # Create sequences
        sequences = self.prepare_sequences(normalized_data, feature_cols)
        print(f"Created {len(sequences)} sequences of length {SEQUENCE_LENGTH}")
        
        # Convert to tensors
        X = torch.FloatTensor(sequences).to(self.device)
        
        # Create data loaders
        dataset = TensorDataset(X)
        train_size = int(len(dataset) * (1 - val_split))
        val_size = len(dataset) - train_size
        
        train_dataset, val_dataset = torch.utils.data.random_split(dataset, [train_size, val_size])
        
        train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)
        
        # Loss and optimizer
        criterion = nn.MSELoss()
        optimizer = torch.optim.Adam(self.model.parameters(), lr=LEARNING_RATE)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode='min', factor=0.5, patience=5, verbose=True
        )
        
        # Training loop
        best_val_loss = float('inf')
        
        for epoch in range(EPOCHS):
            # Training
            self.model.train()
            train_loss = 0.0
            
            for batch in train_loader:
                x = batch[0]
                
                # Forward pass
                reconstructed = self.model(x)
                loss = criterion(reconstructed, x)
                
                # Backward pass
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                optimizer.step()
                
                train_loss += loss.item()
            
            train_loss /= len(train_loader)
            
            # Validation
            self.model.eval()
            val_loss = 0.0
            
            with torch.no_grad():
                for batch in val_loader:
                    x = batch[0]
                    reconstructed = self.model(x)
                    loss = criterion(reconstructed, x)
                    val_loss += loss.item()
            
            val_loss /= len(val_loader)
            scheduler.step(val_loss)
            
            # Save best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self.best_model_state = self.model.state_dict().copy()
            
            if (epoch + 1) % 10 == 0:
                print(f"Epoch {epoch+1}/{EPOCHS} - Train Loss: {train_loss:.6f}, Val Loss: {val_loss:.6f}")
        
        # Load best model
        self.model.load_state_dict(self.best_model_state)
        
        # Calculate threshold from validation data
        self._calculate_threshold(normalized_data, feature_cols)
        
        self.is_trained = True
        print("Training complete!")
        
        return self
    
    def _calculate_threshold(self, data, feature_cols, percentile=95):
        """Calculate anomaly threshold based on reconstruction error distribution"""
        sequences = self.prepare_sequences(data, feature_cols)
        X = torch.FloatTensor(sequences).to(self.device)
        
        errors = self.model.get_reconstruction_error(X)
        
        # Use percentile as threshold
        self.threshold = np.percentile(errors, percentile)
        
        print(f"Anomaly threshold (reconstruction error): {self.threshold:.6f}")
        print(f"Threshold calculated at {percentile}th percentile")
    
    def detect(self, data):
        """
        Detect anomalies in network data
        
        Args:
            data: DataFrame or array of network metrics
            
        Returns:
            Dictionary with predictions, scores, and anomalies
        """
        if not self.is_trained:
            raise ValueError("Model not trained yet!")
        
        feature_cols = ['latency_ms', 'loss_percent', 'utilization_percent', 
                       'jitter_ms', 'packets_per_sec']
        
        # Normalize the data
        if isinstance(data, pd.DataFrame):
            normalized_data = data.copy()
            normalized_data[feature_cols] = self.scaler.transform(data[feature_cols])
            sequences = self.prepare_sequences(normalized_data, feature_cols)
        else:
            # Assume numpy array
            normalized_data = self.scaler.transform(data)
            sequences = self.create_sequences_from_array(normalized_data)
        
        if len(sequences) == 0:
            return {'predictions': [], 'scores': [], 'anomalies': []}
        
        # Convert to tensor
        X = torch.FloatTensor(sequences).to(self.device)
        
        # Get reconstruction errors
        errors = self.model.get_reconstruction_error(X)
        
        # Predict anomalies
        predictions = (errors > self.threshold).astype(int)
        
        # Create result mapping back to original indices
        result = {
            'predictions': predictions.tolist(),
            'scores': errors.tolist(),
            'threshold': self.threshold,
            'anomalies': predictions.tolist().count(1)
        }
        
        return result
    
    def evaluate(self, test_data, test_labels):
        """Evaluate model performance on test data"""
        print("=" * 60)
        print("Evaluating Model Performance")
        print("=" * 60)
        
        result = self.detect(test_data)
        predictions = np.array(result['predictions'])
        
        # Align labels with sequences
        # Labels are for individual samples, but predictions are for sequences
        # We'll evaluate on the last sample of each sequence
        aligned_labels = test_labels[SEQUENCE_LENGTH - 1:]
        
        # Ensure same length
        min_len = min(len(predictions), len(aligned_labels))
        predictions = predictions[:min_len]
        aligned_labels = aligned_labels[:min_len]
        
        # Calculate metrics
        print("\nClassification Report:")
        print(classification_report(aligned_labels, predictions, target_names=['Normal', 'Anomaly']))
        
        print("\nConfusion Matrix:")
        print(confusion_matrix(aligned_labels, predictions))
        
        # ROC-AUC
        scores = np.array(result['scores'][:min_len])
        try:
            auc = roc_auc_score(aligned_labels, scores)
            print(f"\nROC-AUC Score: {auc:.4f}")
        except:
            print("\nCould not calculate ROC-AUC")
        
        return result
    
    def save_model(self, path):
        """Save model, scaler, and threshold"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        # Save model
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'threshold': self.threshold,
            'scaler': self.scaler,
            'config': {
                'feature_dim': FEATURE_DIM,
                'sequence_length': SEQUENCE_LENGTH,
                'hidden_dim': HIDDEN_DIM,
                'latent_dim': LATENT_DIM
            }
        }, path)
        
        print(f"Model saved to {path}")
    
    def load_model(self, path):
        """Load model, scaler, and threshold"""
        checkpoint = torch.load(path, map_location=self.device)
        
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.threshold = checkpoint['threshold']
        self.scaler = checkpoint['scaler']
        
        self.is_trained = True
        print(f"Model loaded from {path}")


def train_model(train_data_path, test_data_path, model_save_path):
    """Main training function"""
    from network_dataset import load_dataset
    
    # Load data
    print("Loading datasets...")
    train_df = load_dataset(train_data_path)
    test_df = load_dataset(test_data_path)
    
    print(f"Train: {len(train_df)} samples, Test: {len(test_df)} samples")
    
    # Initialize detector
    detector = AnomalyDetector()
    
    # Train on normal data only
    detector.train(train_df, labels=train_df['label'].values)
    
    # Evaluate on test data
    detector.evaluate(test_df, test_df['label'].values)
    
    # Save model
    detector.save_model(model_save_path)
    
    return detector


if __name__ == "__main__":
    # Example training
    train_model(
        train_data_path='backend/ml/data/network_train.csv',
        test_data_path='backend/ml/data/network_test.csv',
        model_save_path='backend/ml/models/anomaly_detector.pth'
    )

