import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, confusion_matrix, ConfusionMatrixDisplay)


def evaluate(model, texts, labels, output):
    predictions = model.predict(texts)
    matrix = confusion_matrix(labels, predictions, labels=['ham', 'spam'])
    report = {'accuracy': accuracy_score(labels, predictions),
              'precision': precision_score(labels, predictions, pos_label='spam', zero_division=0),
              'recall': recall_score(labels, predictions, pos_label='spam', zero_division=0),
              'f1': f1_score(labels, predictions, pos_label='spam', zero_division=0),
              'confusion_matrix': matrix.tolist(), 'class_order': ['ham', 'spam']}
    ConfusionMatrixDisplay(matrix, display_labels=['Legitimate', 'Spam']).plot(cmap='Blues')
    plt.title('Held-out test set')
    plt.tight_layout()
    plt.savefig(output / 'confusion_matrix.png', dpi=160)
    plt.close()
    return report
