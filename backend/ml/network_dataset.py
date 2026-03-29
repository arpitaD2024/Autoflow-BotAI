"""
Synthetic Network Telemetry Dataset Generator
Generates realistic network metrics with anomalies for training ML models
"""

import numpy as np
import pandas as pd
import json
import os
from datetime import datetime, timedelta

# Network configuration
LINKS = ['c1-c2', 'c1-c3', 'c2-c4', 'c3-c4', 'c4-e1', 'c4-e2', 'c3-e3', 'c3-e4']
NODES = ['c1', 'c2', 'c3', 'c4', 'e1', 'e2', 'e3', 'e4']

# Normal operating ranges
NORMAL_RANGES = {
    'latency_ms': {'min': 1.0, 'max': 30.0, 'mean': 5.0, 'std': 3.0},
    'loss_percent': {'min': 0.0, 'max': 0.5, 'mean': 0.05, 'std': 0.1},
    'utilization_percent': {'min': 10.0, 'max': 70.0, 'mean': 40.0, 'std': 15.0},
    'jitter_ms': {'min': 0.1, 'max': 5.0, 'mean': 1.0, 'std': 0.5},
    'packets_per_sec': {'min': 100, 'max': 5000, 'mean': 2000, 'std': 800}
}

# Anomaly patterns
ANOMALY_TYPES = {
    'congestion': {
        'utilization_percent': {'min': 85.0, 'max': 99.0},
        'latency_ms': {'min': 50.0, 'max': 200.0},
        'loss_percent': {'min': 1.0, 'max': 5.0}
    },
    'link_failure': {
        'utilization_percent': {'min': 0.0, 'max': 5.0},
        'latency_ms': {'min': 100.0, 'max': 500.0},
        'loss_percent': {'min': 50.0, 'max': 100.0}
    },
    'high_latency': {
        'latency_ms': {'min': 80.0, 'max': 300.0},
        'jitter_ms': {'min': 20.0, 'max': 50.0}
    },
    'packet_loss': {
        'loss_percent': {'min': 5.0, 'max': 30.0},
        'utilization_percent': {'min': 70.0, 'max': 95.0}
    },
    'ddos': {
        'packets_per_sec': {'min': 50000, 'max': 100000},
        'latency_ms': {'min': 100.0, 'max': 500.0},
        'loss_percent': {'min': 10.0, 'max': 50.0}
    },
    'hardware_degradation': {
        'latency_ms': {'min': 40.0, 'max': 100.0},
        'jitter_ms': {'min': 10.0, 'max': 30.0},
        'loss_percent': {'min': 1.0, 'max': 3.0}
    }
}

def generate_normal_sample(timestep=0):
    """Generate a single normal network sample"""
    np.random.seed(timestep)
    sample = {}
    
    # Add temporal correlation (network traffic patterns)
    hour_of_day = (timestep // 3600) % 24
    traffic_factor = 1.0 + 0.3 * np.sin(2 * np.pi * hour_of_day / 24)  # Daily pattern
    
    for metric, params in NORMAL_RANGES.items():
        value = np.random.normal(params['mean'] * traffic_factor, params['std'])
        value = np.clip(value, params['min'], params['max'])
        sample[metric] = round(value, 3)
    
    return sample

def generate_anomaly_sample(anomaly_type, timestep=0):
    """Generate a sample with specific anomaly"""
    np.random.seed(timestep * 1000)
    sample = generate_normal_sample(timestep)
    
    if anomaly_type not in ANOMALY_TYPES:
        anomaly_type = 'congestion'  # Default
    
    anomaly_params = ANOMALY_TYPES[anomaly_type]
    
    for metric, params in anomaly_params.items():
        if metric in sample:
            # Generate value in anomaly range
            value = np.random.uniform(params['min'], params['max'])
            sample[metric] = round(value, 3)
    
    return sample

def generate_dataset(n_samples=10000, anomaly_ratio=0.15, output_path=None):
    """
    Generate a complete network telemetry dataset
    
    Args:
        n_samples: Total number of samples to generate
        anomaly_ratio: Ratio of anomalous samples (0.0 to 1.0)
        output_path: Path to save the dataset
    
    Returns:
        DataFrame with generated data
    """
    n_anomalies = int(n_samples * anomaly_ratio)
    n_normal = n_samples - n_anomalies
    
    print(f"Generating {n_samples} samples ({n_normal} normal, {n_anomalies} anomalous)...")
    
    data = []
    anomaly_types = list(ANOMALY_TYPES.keys())
    
    # Generate normal samples
    for i in range(n_normal):
        base_sample = generate_normal_sample(i)
        base_sample['timestamp'] = i
        base_sample['link'] = LINKS[i % len(LINKS)]
        base_sample['label'] = 0  # 0 = normal
        base_sample['anomaly_type'] = 'normal'
        data.append(base_sample)
    
    # Generate anomalous samples
    for i in range(n_anomalies):
        anomaly_type = anomaly_types[i % len(anomaly_types)]
        base_sample = generate_anomaly_sample(anomaly_type, n_normal + i)
        base_sample['timestamp'] = n_normal + i
        base_sample['link'] = LINKS[i % len(LINKS)]
        base_sample['label'] = 1  # 1 = anomaly
        base_sample['anomaly_type'] = anomaly_type
        data.append(base_sample)
    
    # Shuffle the data
    df = pd.DataFrame(data)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Sort by timestamp to maintain temporal order
    df = df.sort_values('timestamp').reset_index(drop=True)
    
    # Save to file
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"Dataset saved to {output_path}")
        
        # Also save a JSON version for easier loading
        json_path = output_path.replace('.csv', '.json')
        df.to_json(json_path, orient='records', indent=2)
        print(f"Dataset saved to {json_path}")
    
    return df

def load_dataset(path):
    """Load dataset from CSV or JSON"""
    if path.endswith('.json'):
        return pd.read_json(path)
    return pd.read_csv(path)

def get_feature_columns():
    """Return the feature columns for ML training"""
    return ['latency_ms', 'loss_percent', 'utilization_percent', 'jitter_ms', 'packets_per_sec']

def normalize_data(df, feature_columns=None):
    """Normalize the data using Min-Max scaling"""
    if feature_columns is None:
        feature_columns = get_feature_columns()
    
    from sklearn.preprocessing import MinMaxScaler
    scaler = MinMaxScaler()
    
    normalized = df.copy()
    normalized[feature_columns] = scaler.fit_transform(df[feature_columns])
    
    return normalized, scaler

if __name__ == "__main__":
    # Generate training dataset
    print("=" * 60)
    print("Network Telemetry Dataset Generator")
    print("=" * 60)
    
    # Create datasets directory
    os.makedirs('backend/ml/data', exist_ok=True)
    
    # Generate training data (more samples, 15% anomalies)
    train_df = generate_dataset(
        n_samples=10000,
        anomaly_ratio=0.15,
        output_path='backend/ml/data/network_train.csv'
    )
    
    # Generate test data (same distribution)
    test_df = generate_dataset(
        n_samples=2000,
        anomaly_ratio=0.15,
        output_path='backend/ml/data/network_test.csv'
    )
    
    print("\n" + "=" * 60)
    print("Dataset Summary:")
    print("=" * 60)
    print(f"Training samples: {len(train_df)}")
    print(f"Test samples: {len(test_df)}")
    print(f"\nLabel distribution (train):")
    print(train_df['label'].value_counts())
    print(f"\nAnomaly types:")
    print(train_df['anomaly_type'].value_counts())
    print(f"\nFeature statistics:")
    print(train_df[get_feature_columns()].describe())

