"""
Training pipeline for Workflow Risk Predictor (PS2 Hackathon)
Generates workflow data + trains LSTM model
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from process_dataset import generate_dataset, load_dataset, get_feature_columns
from workflow_predictor import WorkflowPredictor, train_model

def main():
    print("=" * 70)
    print("WORKFLOW RISK PREDICTION - ML TRAINING PIPELINE")
    print("=" * 70)

    # Dirs
    os.makedirs('backend/ml/data', exist_ok=True)
    os.makedirs('backend/ml/models', exist_ok=True)
    
    # Generate data
    print("\n[1] Generating workflow telemetry...")
    train_df = generate_dataset(10000, 0.15, 'backend/ml/data/workflow_train.csv')
    test_df = generate_dataset(2000, 0.15, 'backend/ml/data/workflow_test.csv')

    print(f"Train: {train_df.shape}, Test: {test_df.shape}")
    print("Labels:", train_df['label'].value_counts().to_dict())
    print("Risk types:", train_df[train_df['label']==1]['risk_type'].value_counts().to_dict())
    
    # Train
    print("\n[2] Training...")
    predictor = WorkflowPredictor()
    predictor.train(train_df, train_df['label'].values)
    
    # Evaluate
    print("\n[3] Evaluating...")
    result = predictor.evaluate(test_df, test_df['label'].values)
    
    # Save
    print("\n[4] Saving...")
    predictor.save_model('backend/ml/models/sla_risk_predictor.pth')
    
    print("\nCOMPLETE! Model: backend/ml/models/sla_risk_predictor.pth")
    print("Usage: predictor = WorkflowPredictor('path'); predictor.predict_risks(df)")

if __name__ == '__main__':
    main()

