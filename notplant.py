import tensorflow as tf
from tensorflow.keras.datasets import cifar100
import numpy as np
import os
from PIL import Image

# Load CIFAR-100 (general objects: cars, furniture, animals, etc.)
(x_train, y_train), (x_test, y_test) = cifar100.load_data()

print(f"Total CIFAR-100 images available: {len(x_train) + len(x_test)}")

# Combine train and test sets, we just need raw images
all_cifar_images = np.concatenate([x_train, x_test], axis=0)

# Save a subset as "not_plant" images
os.makedirs('dataset/not_plant', exist_ok=True)

# Use 6000 random images (roughly matching your average disease class size)
np.random.seed(42)
indices = np.random.choice(len(all_cifar_images), size=6000, replace=False)

print("Saving 'not plant' images...")
for i, idx in enumerate(indices):
    img_array = all_cifar_images[idx]
    img = Image.fromarray(img_array)
    img = img.resize((224, 224))  # Match your model's input size
    img.save(f'dataset/not_plant/cifar_{i}.jpg')
    
    if (i + 1) % 1000 == 0:
        print(f"  Saved {i+1}/6000 images...")

print("✓ Done! 'Not plant' images saved to dataset/not_plant/")