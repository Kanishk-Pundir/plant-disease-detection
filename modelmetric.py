import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from sklearn.metrics import classification_report, confusion_matrix
import numpy as np
import json

# Load model
print("Loading plant detector model...")
model = load_model('models/plant_detector_model.h5')
print("✓ Model loaded")

# Load class indices
with open('models/plant_detector_classes.json', 'r') as f:
    class_indices = json.load(f)

print(f"Class mapping: {class_indices}")

# Load test data using the same preprocessing as training (MobileNetV2 = rescale 1./255)
test_datagen = ImageDataGenerator(rescale=1./255)

test_generator = test_datagen.flow_from_directory(
    'dataset/plant_detector',   # Your binary dataset folder
    target_size=(224, 224),
    batch_size=32,
    class_mode='binary',
    shuffle=False
)

print(f"\nTest samples: {test_generator.samples}")

# Make predictions
print("\nRunning predictions...")
predictions = model.predict(test_generator, verbose=1)
y_pred = (predictions > 0.5).astype(int).flatten()
y_true = test_generator.classes

# Results
print("\n" + "="*50)
print("PLANT DETECTOR - PERFORMANCE METRICS")
print("="*50)

overall_accuracy = np.mean(y_pred == y_true)
print(f"\nOverall Accuracy: {overall_accuracy * 100:.2f}%")

print("\nDetailed Classification Report:")
print(classification_report(
    y_true,
    y_pred,
    target_names=list(class_indices.keys()),
    digits=4
))

print("\nConfusion Matrix:")
cm = confusion_matrix(y_true, y_pred)
class_names = list(class_indices.keys())
print(f"{'':>15} {'Predicted ' + class_names[0]:>20} {'Predicted ' + class_names[1]:>20}")
for i, row in enumerate(cm):
    print(f"{'Actual ' + class_names[i]:>15} {row[0]:>20} {row[1]:>20}")