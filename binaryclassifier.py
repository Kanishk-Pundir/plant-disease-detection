import tensorflow as tf
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint
import json

print("="*60)
print("Training Plant/Not-Plant Binary Classifier")
print("="*60)

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 15  # Binary task converges faster than 38-class problem

# Data generators with augmentation
train_datagen = ImageDataGenerator(
    rescale=1./255,
    rotation_range=20,
    width_shift_range=0.2,
    height_shift_range=0.2,
    zoom_range=0.2,
    horizontal_flip=True,
    validation_split=0.2
)

train_generator = train_datagen.flow_from_directory(
    'dataset/plant_detector',
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='binary',  # KEY DIFFERENCE: binary, not categorical
    subset='training'
)

validation_generator = train_datagen.flow_from_directory(
    'dataset/plant_detector',
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='binary',
    subset='validation'
)

print(f"\nClass mapping: {train_generator.class_indices}")
# This will show something like {'not_plant': 0, 'plant': 1}

# Save this mapping - you'll need it during inference
with open('models/plant_detector_classes.json', 'w') as f:
    json.dump(train_generator.class_indices, f)

# Build a LIGHTWEIGHT model (this is a simple task, doesn't need huge capacity)
base_model = MobileNetV2(
    input_shape=(224, 224, 3),
    include_top=False,
    weights='imagenet'
)
base_model.trainable = False  # Freeze everything - simple task doesn't need fine-tuning

model = models.Sequential([
    base_model,
    layers.GlobalAveragePooling2D(),
    layers.Dropout(0.3),
    layers.Dense(64, activation='relu'),  # Much smaller than your disease classifier
    layers.Dropout(0.2),
    layers.Dense(1, activation='sigmoid')  # Binary output: single neuron, sigmoid
])

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss='binary_crossentropy',  # KEY: binary, not categorical cross-entropy
    metrics=['accuracy']
)

print("\nModel architecture:")
model.summary()

# Callbacks
early_stop = EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)
checkpoint = ModelCheckpoint('models/plant_detector_model.h5', save_best_only=True, monitor='val_accuracy', mode='max')

print("\nStarting training...\n")

history = model.fit(
    train_generator,
    validation_data=validation_generator,
    epochs=EPOCHS,
    callbacks=[early_stop, checkpoint]
)

# Save final model
model.save('models/plant_detector_model.h5')

print("\n" + "="*60)
print("PLANT DETECTOR TRAINING COMPLETE")
print("="*60)
print(f"Final validation accuracy: {max(history.history['val_accuracy'])*100:.2f}%")