# AI Medical Diagnosis Assistant

## Overview

AI Medical Diagnosis Assistant is an intelligent and interactive healthcare system developed using Artificial Intelligence and Deep Learning. It assists healthcare professionals in analyzing patient information, medical reports, chest X-ray images, and brain MRI scans.

The application integrates multiple medical analysis modules into a centralized platform, helping identify abnormal medical values, estimate potential health risks, maintain patient records, and provide useful clinical insights.

## Key Features

### 1. Chest X-ray Analysis
- AI-based analysis of chest X-ray images.
- Uses a pretrained DenseNet-121-based model.
- Supports 14 CheXpert labels for identifying potential radiographic findings.

### 2. Brain MRI Analysis
- Deep-learning-based brain MRI classification.
- Uses a pretrained ResNet-50-based model.
- Classifies images into four categories:
  - Glioma
  - Meningioma
  - No Tumor
  - Pituitary Tumor

### 3. Blood Report Analysis
- Upload and process medical reports in PDF format.
- Extract relevant laboratory parameters.
- Identify values outside configured reference ranges.
- Provide a summarized interpretation of blood report findings.

### 4. Patient Management
- Doctor authentication.
- Patient registration and profile management.
- Maintain and access patient medical records.
- Organize patient-related information.

### 5. Blood Report Comparison
- Compare previous and current blood report values.
- Help review changes in laboratory parameters over time.

### 6. AI Clinical Assistant
- Provides clinical information and assistance.
- Helps users understand medical findings and available information.

### 7. Interactive Analytics Dashboard
- Centralized dashboard for accessing system information.
- Displays relevant patient and medical analysis summaries.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend | Flask |
| Frontend | HTML, CSS |
| Database | SQLite |
| Deep Learning | PyTorch |
| Image Processing | Pillow, Torchvision |
| Image Classification | DenseNet-121, ResNet-50 |
| Medical Report Processing | PDF text extraction and parsing |
| Machine Learning Metrics | Scikit-learn |

## Model Information

**Chest X-ray Model:**  
Pretrained DenseNet-121-based model from Hugging Face.

Model: [itsomk/chexpert-densenet121](https://huggingface.co/itsomk/chexpert-densenet121)

**Brain MRI Model:**  
Pretrained ResNet-50-based model from Hugging Face.

Model: [rAhuL45647/brain-mri-resnet50](https://huggingface.co/rAhuL45647/brain-mri-resnet50)

The pretrained models are integrated into the application for inference rather than trained from scratch as part of this project.

## Project Structure

```text
AI-Medical-Diagnosis-Assistant/
│
├── app.py
│
├── database/
│
├── models/
│   ├── blood_reports_parser.py
│   ├── clinical_assistant.py
│   ├── evaluation.py
│   ├── mri_model.py
│   └── xray_model.py
│
├── static/
│   ├── css/
│   └── uploads/
│
├── templates/
│
├── mri_evaluation_results/
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/svignesh-cmyk/AI-Medical-Diagnosis-Assistant.git
cd AI-Medical-Diagnosis-Assistant
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the application

Set up the required database and model dependencies. Configure any required API keys or environment variables locally.

### 5. Run the application

```bash
python app.py
```

Open the local Flask application in your browser using the address printed by the application.

## Performance Evaluation

The project includes an evaluation module for measuring model performance.

The intended evaluation metrics include:

- Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix

Actual performance results should be added after evaluation using a separate labelled test dataset.

## Future Enhancements

- Improve model performance through further validation and fine-tuning.
- Expand medical image classification capabilities.
- Enhance medical report extraction and interpretation.
- Integrate electronic health records.
- Improve clinical decision-support capabilities.
- Strengthen data privacy and security.

## Application Screenshots

### 1. Doctor Dashboard
Centralized dashboard for patient management, reports and AI analysis.

![Doctor Dashboard](screenshots/doctor-dashboard.png)

### 2. Analytics Dashboard
Provides an overview of patient records, medical reports and imaging analysis activity.

![Analytics Dashboard](screenshots/analytics-dashboard.png)

### 3. Chest X-ray Analysis
AI-assisted chest X-ray screening using a pretrained DenseNet-121-based model.

![Chest X-ray Analysis](screenshots/chest-xray-analysis.png)

### 4. Brain MRI Analysis
Brain MRI classification using a pretrained ResNet-50-based model.

![Brain MRI Analysis](screenshots/brain-mri-analysis.png)

## Disclaimer

This project is developed for academic and research purposes. AI-generated predictions and interpretations are intended to assist healthcare professionals and must not be treated as definitive medical diagnoses. Clinical decisions should always be made by qualified healthcare professionals.

## Author

**V V S Vignesh**

GitHub: [svignesh-cmyk](https://github.com/svignesh-cmyk)