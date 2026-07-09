import tensorflow as tf
from tensorflow import keras
from keras.applications import EfficientNetB0
from keras.applications.efficientnet import preprocess_input  # CHANGED
from keras import layers, models
from keras.preprocessing.image import ImageDataGenerator
from keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
import json
import os

print("="*60)
print("EfficientNetB0 - CORRECTED Two-Phase Training")
print("="*60)

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
os.makedirs('models', exist_ok=True)

# CHANGED: Using EfficientNet's own preprocessing + reduced augmentation
train_datagen = ImageDataGenerator(
    preprocessing_function=preprocess_input,  # CHANGED from rescale=1./255
    rotation_range=20,                         # REDUCED from 40
    width_shift_range=0.15,                    # REDUCED from 0.3
    height_shift_range=0.15,                   # REDUCED from 0.3
    shear_range=0.1,                           # REDUCED from 0.3
    zoom_range=0.15,                           # REDUCED from 0.3
    horizontal_flip=True,
    vertical_flip=False,                       # REMOVED vertical flip
    brightness_range=[0.9, 1.1],               # REDUCED from [0.8, 1.2]
    fill_mode='nearest',
    validation_split=0.2
)

test_datagen = ImageDataGenerator(
    preprocessing_function=preprocess_input   # CHANGED from rescale=1./255
)

train_generator = train_datagen.flow_from_directory(
    'dataset/train',
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical',
    subset='training'
)

validation_generator = train_datagen.flow_from_directory(
    'dataset/train',
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical',
    subset='validation'
)

test_generator = test_datagen.flow_from_directory(
    'dataset/test',
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical',
    shuffle=False
)

num_classes = len(train_generator.class_indices)
print(f"\nNumber of classes: {num_classes}")

with open('models/class_indices.json', 'w') as f:
    json.dump(train_generator.class_indices, f, indent=2)

# ================================================================
# PHASE 1: Train only the custom head (base model fully frozen)
# ================================================================
print("\n" + "="*60)
print("PHASE 1: Training custom head (base model frozen)")
print("="*60)

base_model = EfficientNetB0(
    input_shape=(224, 224, 3),
    include_top=False,
    weights='imagenet'
)

base_model.trainable = False

model = models.Sequential([
    base_model,
    layers.GlobalAveragePooling2D(),
    layers.BatchNormalization(),
    layers.Dropout(0.4),
    layers.Dense(256, activation='relu'),
    layers.BatchNormalization(),
    layers.Dropout(0.3),
    layers.Dense(128, activation='relu'),
    layers.Dropout(0.2),
    layers.Dense(num_classes, activation='softmax')
])

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

print(f"\nTrainable parameters: {model.count_params():,}")

phase1_checkpoint = ModelCheckpoint(
    'models/phase1_best.keras',               # CHANGED to .keras format
    save_best_only=True,
    monitor='val_accuracy',
    mode='max',
    verbose=1
)

phase1_early_stop = EarlyStopping(
    monitor='val_loss',                        # CHANGED to val_loss
    patience=7,
    restore_best_weights=True,
    verbose=1
)

print("\nStarting Phase 1 training...")
history_phase1 = model.fit(
    train_generator,
    validation_data=validation_generator,
    epochs=15,
    callbacks=[phase1_checkpoint, phase1_early_stop],
    verbose=1
)

phase1_accuracy = max(history_phase1.history['val_accuracy'])
print(f"\n✓ Phase 1 complete!")
print(f"  Best validation accuracy: {phase1_accuracy*100:.2f}%")

# ================================================================
# PHASE 2: Unfreeze last 20 layers and fine-tune
# ================================================================
print("\n" + "="*60)
print("PHASE 2: Fine-tuning last 20 layers of EfficientNetB0")
print("="*60)

# Load best weights from phase 1
model.load_weights('models/phase1_best.keras')  # CHANGED to .keras

# Unfreeze last 20 layers
base_model.trainable = True
for layer in base_model.layers[:-20]:
    layer.trainable = False

trainable_count = sum(1 for layer in base_model.layers if layer.trainable)
print(f"\nUnfrozen layers in base model: {trainable_count}")

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=0.00001),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

print(f"Trainable parameters: {model.count_params():,}")

phase2_checkpoint = ModelCheckpoint(
    'models/crop_disease_efficientnet.keras',  # CHANGED to .keras
    save_best_only=True,
    monitor='val_accuracy',
    mode='max',
    verbose=1
)

phase2_early_stop = EarlyStopping(
    monitor='val_loss',                        # CHANGED to val_loss
    patience=10,
    restore_best_weights=True,
    verbose=1
)

phase2_reduce_lr = ReduceLROnPlateau(
    monitor='val_loss',
    factor=0.5,
    patience=5,
    min_lr=1e-8,
    verbose=1
)

print("\nStarting Phase 2 fine-tuning...")
history_phase2 = model.fit(
    train_generator,
    validation_data=validation_generator,
    epochs=20,
    callbacks=[phase2_checkpoint, phase2_early_stop, phase2_reduce_lr],
    verbose=1
)

# Final Evaluation
print("\n" + "="*60)
print("FINAL EVALUATION ON TEST SET")
print("="*60)

model.load_weights('models/crop_disease_efficientnet.keras')  # CHANGED
test_loss, test_accuracy = model.evaluate(test_generator, verbose=1)

print(f"\n{'='*60}")
print(f"Phase 1 best val accuracy:  {phase1_accuracy*100:.2f}%")
print(f"Phase 2 best val accuracy:  {max(history_phase2.history['val_accuracy'])*100:.2f}%")
print(f"FINAL TEST ACCURACY:        {test_accuracy*100:.2f}%")
print(f"{'='*60}")

model.save('models/crop_disease_efficientnet.keras')
print("\n✓ Final model saved as 'models/crop_disease_efficientnet.keras'")