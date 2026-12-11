"""
Minimal test to verify training pipeline works with dummy data.
"""
import numpy as np
from ml_core import train
from config import DEFAULT_CLASSES, FEATURE_DIM

def test_training():
    # Create dummy data: 2 classes, 5 samples each, 63 features
    np.random.seed(42)
    features_by_class = {
        'BONJOUR': [np.random.rand(FEATURE_DIM) for _ in range(5)],
        'MERCI': [np.random.rand(FEATURE_DIM) for _ in range(5)]
    }
    labels = ['BONJOUR'] * 5 + ['MERCI'] * 5

    print(f'Training on {len(labels)} samples...')
    pipe, acc, conf, report = train(features_by_class, labels, test_size=0.2)

    print(f'Accuracy: {acc:.4f}')
    print(f'Confidence: {conf.tolist()}')
    print(f'Report keys: {list(report.keys())}')

    # Verify model was saved
    from pathlib import Path
    assert Path('models/gesture_model.joblib').exists()
    assert Path('models/label_names.json').exists()
    assert Path('models/metrics.json').exists()

    print('Training test completed successfully!')

if __name__ == '__main__':
    test_training()