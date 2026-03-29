"""
Training script for Network Anomaly Detection Model
Run this script to generate data and train the LSTM Autoencoder
"""

import os
import sys

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from network_dataset import generate_dataset, load_dataset, get_feature_columns
from anomaly_detector import AnomalyDetector, train_model

def main():
    print("=" * 70)
    print("NETWORK ANOMALY DETECTION - ML TRAINING PIPELINE")
    print("=" * 70)
    
    # Step 1: Generate synthetic training data
    print("\n[STEP 1] Generating synthetic network telemetry data...")
    print("-" * 50)
    
    # Create data directory
    os.makedirs('backend/ml/data', exist_ok=True)
    os.makedirs('backend/ml/models', exist_ok=True)
    os.makedirs('backend/ml/logs', exist_ok=True)
    
    # Generate training data (10,000 samples, 15% anomalies)
    train_df = generate_dataset(
        n_samples=10000,
        anomaly_ratio=0.15,
        output_path='backend/ml/data/network_train.csv'
    )
    
    # Generate test data (2,000 samples, 15% anomalies)
    test_df = generate_dataset(
        n_samples=2000,
        anomaly_ratio=0.15,
        output_path='backend/ml/data/network_test.csv'
    )
    
    print(f"\nTraining data shape: {train_df.shape}")
    print(f"Test data shape: {test_df.shape}")
    print(f"\nLabel distribution (train):")
    print(train_df['label'].value_counts())
    print(f"\nAnomaly types in training data:")
    print(train_df[train_df['label'] == 1]['anomaly_type'].value_counts())
    
    # Step 2: Train the LSTM Autoencoder
    print("\n[STEP 2] Training LSTM Autoencoder...")
    print("-" * 50)
    
    # Initialize detector
    detector = AnomalyDetector()
    
    # Train on normal data
    # We only use normal data (label=0) to train the autoencoder
    # This way it learns what "normal" looks like
    normal_data = train_df[train_df['label'] == 0]
    print(f"Training on {len(normal_data)} normal samples")
    
    detector.train(train_df, labels=train_df['label'].values)
    
    # Step 3: Evaluate on test data
    print("\n[STEP 3] Evaluating model performance...")
    print("-" * 50)
    
    result = detector.evaluate(test_df, test_df['label'].values)
    
    print(f"\nAnomalies detected in test set: {result['anomalies']}")
    print(f"Detection threshold: {result['threshold']:.6f}")
    
    # Step 4: Save the trained model
    print("\n[STEP 4] Saving trained model...")
    print("-" * 50)
    
    detector.save_model('backend/ml/models/anomaly_detector.pth')
    
    print("\n" + "=" * 70)
    print("TRAINING COMPLETE!")
    print("=" * 70)
    print("\nModel saved to: backend/ml/models/anomaly_detector.pth")
    print("\nTo use the model for inference:")
    print("  from anomaly_detector import AnomalyDetector")
    print("  detector = AnomalyDetector('backend/ml/models/anomaly_detector.pth')")
    print("  result = detector.detect(your_dataframe)")
    
    return detector


if __name__ == "__main__":
    main()

