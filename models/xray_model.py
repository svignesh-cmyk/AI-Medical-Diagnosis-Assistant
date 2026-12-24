import torch
from torchvision import models, transforms
from safetensors.torch import load_file
from huggingface_hub import hf_hub_download
from PIL import Image


# --------------------------------------------------
# Model configuration
# --------------------------------------------------

REPO_ID = "itsomk/chexpert-densenet121"
FILENAME = "pytorch_model.safetensors"


# Original model labels
LABELS = [
    "No Finding",
    "Enlarged Cardiomediastinum",
    "Cardiomegaly",
    "Lung Opacity",
    "Lung Lesion",
    "Edema",
    "Consolidation",
    "Pneumonia",
    "Atelectasis",
    "Pneumothorax",
    "Pleural Effusion",
    "Pleural Other",
    "Fracture",
    "Support Devices"
]


# --------------------------------------------------
# Findings we want to show in our application
# --------------------------------------------------

SELECTED_FINDINGS = [
    "Pneumonia",
    "Pneumothorax",
    "Pleural Effusion",
    "Lung Opacity",
    "Lung Lesion",
    "Consolidation",
    "Atelectasis",
    "Edema",
    "Cardiomegaly",
    "Enlarged Cardiomediastinum",
    "No Finding"
]


# --------------------------------------------------
# Build model
# --------------------------------------------------

class DenseNet121_CheXpert(torch.nn.Module):

    def __init__(self, num_labels=14):

        super().__init__()

        self.densenet = models.densenet121(weights=None)

        num_features = self.densenet.classifier.in_features

        self.densenet.classifier = torch.nn.Linear(
            num_features,
            num_labels
        )

    def forward(self, x):

        return self.densenet(x)


# --------------------------------------------------
# Load trained model
# --------------------------------------------------

def load_xray_model():

    model_path = hf_hub_download(
        repo_id=REPO_ID,
        filename=FILENAME
    )

    model = DenseNet121_CheXpert(
        num_labels=len(LABELS)
    )

    state = load_file(model_path)

    model.load_state_dict(
        state,
        strict=False
    )

    model.eval()

    return model


# --------------------------------------------------
# Image preprocessing
# --------------------------------------------------

preprocess = transforms.Compose([

    transforms.Resize((224, 224)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# --------------------------------------------------
# Load model once
# --------------------------------------------------

model = load_xray_model()


# --------------------------------------------------
# X-ray prediction
# --------------------------------------------------

def predict_xray(image_path):

    image = Image.open(image_path).convert("RGB")

    image_tensor = preprocess(image)

    image_tensor = image_tensor.unsqueeze(0)

    with torch.no_grad():

        logits = model(image_tensor)

        probabilities = torch.sigmoid(logits)[0]


    results = []

    for label, probability in zip(
        LABELS,
        probabilities
    ):

        if label in SELECTED_FINDINGS:

            confidence = float(probability) * 100

            results.append({
                "label": label,
                "confidence": round(confidence, 2)
            })


    # Highest score first
    results.sort(
        key=lambda x: x["confidence"],
        reverse=True
    )

    return results