"""
Synthetic Enterprise Workflow Dataset Generator
Generates realistic workflow metrics with anomalies for training ML models (PS2 Hackathon)
"""

import numpy as np
import pandas as pd
import json
import os
from datetime import datetime, timedelta

# Workflow configuration
WORKFLOWS = ['procurement', 'onboarding', 'contract', 'payment', 'ticket-escalation']
AGENTS = ['proc-agent', 'hr-agent', 'legal-agent', 'finance-agent', 'support-agent']

# Normal operating ranges (minutes, percentages)
NORMAL_RANGES = {
    'task_duration_ms': {'min': 60000, 'max': 1800000, 'mean': 300000, 'std': 120000},  # 1min-30min, mean 5min
    'stall_pct': {'min': 0.0, 'max': 5.0, 'mean': 0.5, 'std': 1.0},
    'queue_len_pct': {'min': 10.0, 'max': 70.0, 'mean': 40.0, 'std': 15.0},
    'delay_var_ms': {'min': 1000, 'max': 300000, 'mean': 60000, 'std': 30000},  # 1s-5min var
    'task_volume_per_min': {'min': 1, 'max': 50, 'mean': 20, 'std': 10}
}

# Anomaly patterns (SLA risks for workflow monitors)
ANOMALY_TYPES = {
    'sla_breach': {
        'task_duration_ms': {'min': 3600000, 'max': 14400000},  # >1hr
        'queue_len_pct': {'min': 80.0, 'max': 100.0},
        'stall_pct': {'min': 10.0, 'max': 30.0}
    },
    'agent_failure': {
        'stall_pct': {'min': 40.0, 'max': 90.0},
        'task_duration_ms': {'min': 7200000, 'max': 43200000},  # 2hr+
        'queue_len_pct': {'min': 70.0, 'max': 95.0}
    },
    'high_volume_bottleneck': {
        'task_volume_per_min': {'min': 100, 'max': 500},
        'queue_len_pct': {'min': 85.0, 'max': 100.0},
        'delay_var_ms': {'min': 180000, 'max': 900000}  # 3-15min var
    },
    'escalation_needed': {
        'stall_pct': {'min': 20.0, 'max': 50.0},
        'task_duration_ms': {'min': 1800000, 'max': 7200000},  # 30min-2hr
        'delay_var_ms': {'min': 120000, 'max': 600000}
    },
    'resource_contention': {
        'queue_len_pct': {'min': 75.0, 'max': 99.0},
        'task_volume_per_min': {'min': 60, 'max': 200},
        'stall_pct': {'min': 5.0, 'max': 15.0}
    },
    'decision_delay': {
        'task_duration_ms': {'min': 2400000, 'max': 10800000},  # 40min-3hr
        'delay_var_ms': {'min': 240000, 'max': 1200000},
        'stall_pct': {'min': 8.0, 'max': 25.0}
    }
}

def generate_normal_sample(timestep=0):
    "Generate a single normal workflow sample"
    np.random.seed(timestep)
    sample = {}
    
    # Add temporal correlation (business hours pattern)
    hour_of_day = (timestep // 3600) % 24
    workload_factor = 1.0 + 0.4 * np.sin(2 * np.pi * (hour_of_day - 9) / 8) if 9 <= hour_of_day <= 17 else 0.3  # 9-5 peak
    
    for metric, params in NORMAL_RANGES.items():
        value = np.random.normal(params['mean'] * workload_factor, params['std'])
        value = np.clip(value, params['min'], params['max'])
        sample[metric] = round(value, 0)
    
    return sample

def generate_anomaly_sample(anomaly_type, timestep=0):
    "Generate a sample with specific workflow anomaly"
    np.random.seed(timestep * 1000)
    sample = generate_normal_sample(timestep)
    
    if anomaly_type not in ANOMALY_TYPES:
        anomaly_type = 'sla_breach'  # Default
    
    anomaly_params = ANOMALY_TYPES[anomaly_type]
    
    for metric, params in anomaly_params.items():
        if metric in sample:
            value = np.random.uniform(params['min'], params['max'])
            sample[metric] = round(value, 0)
    
    return sample

def generate_dataset(n_samples=10000, anomaly_ratio=0.15, output_path=None):
    "Generate a complete workflow telemetry dataset for agentic systems"
    n_anomalies = int(n_samples * anomaly_ratio)
    n_normal = n_samples - n_anomalies
    
    print(f"Generating {n_samples} workflow samples ({n_normal} normal, {n_anomalies} anomalous)...")
    
    data = []
    anomaly_types = list(ANOMALY_TYPES.keys())
    
    # Generate normal samples
    for i in range(n_normal):
        base_sample = generate_normal_sample(i)
        base_sample['timestamp'] = i
        base_sample['workflow'] = WORKFLOWS[i % len(WORKFLOWS)]
        base_sample['agent'] = AGENTS[i % len(AGENTS)]
        base_sample['label'] = 0  # 0 = healthy
        base_sample['risk_type'] = 'healthy'
        data.append(base_sample)
    
    # Generate anomalous samples
    for i in range(n_anomalies):
        anomaly_type = anomaly_types[i % len(anomaly_types)]
        base_sample = generate_anomaly_sample(anomaly_type, n_normal + i)
        base_sample['timestamp'] = n_normal + i
        base_sample['workflow'] = WORKFLOWS[i % len(WORKFLOWS)]
        base_sample['agent'] = AGENTS[i % len(AGENTS)]
        base_sample['label'] = 1  # 1 = risk
        base_sample['risk_type'] = anomaly_type
        data.append(base_sample)
    
    # Shuffle then sort by timestamp
    df = pd.DataFrame(data)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    df = df.sort_values('timestamp').reset_index(drop=True)
    
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"Dataset saved to {output_path}")
        json_path = output_path.replace('.csv', '.json')
        df.to_json(json_path, orient='records', indent=2)
        print(f"JSON saved to {json_path}")
    
    return df

def load_dataset(path):
    "Load dataset from CSV or JSON"
    if path.endswith('.json'):
        return pd.read_json(path)
    return pd.read_csv(path)

def get_feature_columns():
    "Workflow feature columns for ML"
    return ['task_duration_ms', 'stall_pct', 'queue_len_pct', 'delay_var_ms', 'task_volume_per_min']

def normalize_data(df, feature_columns=None):
    "Normalize data"
    if feature_columns is None:
        feature_columns = get_feature_columns()
    
    from sklearn.preprocessing import MinMaxScaler
    scaler = MinMaxScaler()
    normalized = df.copy()
    normalized[feature_columns] = scaler.fit_transform(df[feature_columns])
    return normalized, scaler

if __name__ == '__main__':
    os.makedirs('backend/ml/data', exist_ok=True)
    train_df = generate_dataset(10000, 0.15, 'backend/ml/data/workflow_train.csv')
    test_df = generate_dataset(2000, 0.15, 'backend/ml/data/workflow_test.csv')
    print(train_df[get_feature_columns()].describe())

