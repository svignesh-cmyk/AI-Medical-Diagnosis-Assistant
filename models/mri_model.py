import torch
from torchvision import models, transforms
from huggingface_hub import hf_hub_download
from PIL import Image


REPO_ID = "rAhuL45647/brain-mri-resnet50"
MODEL_FILENAME = "brain_mri_resnet50_v0.1.0.pt"


LABELS = [
    "Glioma",
    "Meningioma",
    "No Tumor",
    "Pituitary"
]


def load_mri_model():

    model_path = hf_hub_download(
        repo_id=REPO_ID,
        filename=MODEL_FILENAME
    )

    model = models.resnet50(
        weights=None
    )

    model.fc = torch.nn.Sequential(
        torch.nn.Dropout(0.4),
        torch.nn.Linear(
            model.fc.in_features,
            4
        )
    )

    checkpoint = torch.load(
        model_path,
        map_location="cpu"
    )

    model.load_state_dict(
        checkpoint,
        strict=True
    )

    model.eval()

    return model


preprocess = transforms.Compose([

    transforms.Resize(
        (224, 224)
    ),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[
            0.485,
            0.456,
            0.406
        ],
        std=[
            0.229,
            0.224,
            0.225
        ]
    )
])


model = load_mri_model()


def predict_mri(image_path):

    image = Image.open(
        image_path
    ).convert("RGB")

    image_tensor = preprocess(
        image
    ).unsqueeze(0)

    with torch.no_grad():

        logits = model(
            image_tensor
        )

        probabilities = torch.softmax(
            logits,
            dim=1
        )[0]

    results = []

    for label, probability in zip(
        LABELS,
        probabilities
    ):

        confidence = float(
            probability
        ) * 100

        results.append({
            "label": label,
            "confidence": round(
                confidence,
                2
            )
        })

    results.sort(
        key=lambda x: x["confidence"],
        reverse=True
    )

    return results