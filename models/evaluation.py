
import os
import torch
import pandas as pd
import numpy as np

from torch.utils.data import DataLoader
from torchvision import datasets
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

from mri_model import model, preprocess, LABELS


# 1. Dataset location
TEST_DIR = r"c:\Users\LENOVO\Downloads\archive (5)\Testing\Testing"

# 2. Device selection
device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Device:", device)

# 3. Load testing images
test_dataset = datasets.ImageFolder(
    root=TEST_DIR,
    transform=preprocess
)

print("\nDataset classes:", test_dataset.classes)
print("Total testing images:", len(test_dataset))

# 4. Verify class order
# Map dataset folder names to the model's output indices
folder_to_model = {
    "glioma": 0,
    "meningioma": 1,
    "notumor": 2,
    "pituitary": 3
}

folder_idx_to_model_idx = {
    test_dataset.class_to_idx[folder]: folder_to_model[folder]
    for folder in test_dataset.classes
}

print("Class mapping:", folder_idx_to_model_idx)

# Verify all dataset classes are recognized
if set(test_dataset.classes) != set(folder_to_model.keys()):
    raise ValueError("Unexpected dataset folder names!")

# Convert ImageFolder indices to model output indices
folder_idx_to_model_idx = {
    test_dataset.class_to_idx[folder]: folder_to_model[folder]
    for folder in test_dataset.classes
}

print("Class mapping:", folder_idx_to_model_idx)

# 5. Create DataLoader
test_loader = DataLoader(
    test_dataset,
    batch_size=16,
    shuffle=False,
    num_workers=0
)

# 6. Prepare model
model = model.to(device)
model.eval()

actual_labels = []
predicted_labels = []
confidence_scores = []
image_paths = []

# 7. Run predictions
print("\nEvaluating MRI model...")

with torch.inference_mode():

    for images, labels in test_loader:

        images = images.to(device)

        outputs = model(images)

        probabilities = torch.softmax(
            outputs, dim=1
        )

        predictions = torch.argmax(
            probabilities, dim=1
        )

        confidence = torch.max(
            probabilities, dim=1
        ).values

        actual_labels.extend(
    folder_idx_to_model_idx[int(label)]
    for label in labels
)
        predicted_labels.extend(
            predictions.cpu().numpy()
        )
        confidence_scores.extend(
            confidence.cpu().numpy()
        )

# 8. Calculate performance metrics
accuracy = accuracy_score(
    actual_labels, predicted_labels
)

precision = precision_score(
    actual_labels,
    predicted_labels,
    average="macro",
    zero_division=0
)

recall = recall_score(
    actual_labels,
    predicted_labels,
    average="macro",
    zero_division=0
)

f1 = f1_score(
    actual_labels,
    predicted_labels,
    average="macro",
    zero_division=0
)

print("\n========== MRI MODEL RESULTS ==========")

print(f"Accuracy:  {accuracy * 100:.2f}%")
print(f"Precision: {precision:.4f}")
print(f"Recall:    {recall:.4f}")
print(f"F1-score:  {f1:.4f}")

# 9. Category-wise classification report
print("\n========== CLASSIFICATION REPORT ==========")

print(
    classification_report(
        actual_labels,
        predicted_labels,
        labels=list(range(len(LABELS))),
        target_names=LABELS,
        zero_division=0
    )
)

# 10. Confusion matrix
cm = confusion_matrix(
    actual_labels,
    predicted_labels,
    labels=list(range(len(LABELS)))
)

print("\n========== CONFUSION MATRIX ==========")
print(cm)

# 11. Save results
os.makedirs("mri_evaluation_results", exist_ok=True)

pd.DataFrame({
    "Metric": [
        "Accuracy",
        "Macro Precision",
        "Macro Recall",
        "Macro F1-score"
    ],
    "Score": [
        accuracy,
        precision,
        recall,
        f1
    ]
}).to_csv(
    "mri_evaluation_results/metrics.csv",
    index=False
)

report = classification_report(
    actual_labels,
    predicted_labels,
    labels=list(range(len(LABELS))),
    target_names=LABELS,
    zero_division=0,
    output_dict=True
)

pd.DataFrame(report).transpose().to_csv(
    "mri_evaluation_results/classification_report.csv"
)

pd.DataFrame(
    cm,
    index=LABELS,
    columns=LABELS
).to_csv(
    "mri_evaluation_results/confusion_matrix.csv"
)

print("\nEvaluation completed!")
print("Results saved in mri_evaluation_results/")
