import os
import shutil

# Create binary classification dataset structure
os.makedirs('dataset/plant_detector/plant', exist_ok=True)
os.makedirs('dataset/plant_detector/not_plant', exist_ok=True)

print("Organizing 'plant' images from existing dataset...")

# Copy a sample of images from EACH disease class (your existing train folder)
plant_source = 'dataset/train'
plant_count = 0

for disease_folder in os.listdir(plant_source):
    folder_path = os.path.join(plant_source, disease_folder)
    if os.path.isdir(folder_path):
        images = [f for f in os.listdir(folder_path) if f.endswith(('.jpg', '.jpeg', '.png', '.JPG'))]
        
        # Take up to 160 images per disease class (38 classes × 160 ≈ 6000, matching not_plant count)
        sample_size = min(160, len(images))
        sampled_images = images[:sample_size]
        
        for img_name in sampled_images:
            src = os.path.join(folder_path, img_name)
            dst = os.path.join('dataset/plant_detector/plant', f"{disease_folder}_{img_name}")
            shutil.copy2(src, dst)
            plant_count += 1

print(f"✓ Copied {plant_count} 'plant' images")

# Move the not_plant images we generated earlier
not_plant_source = 'dataset/not_plant'
not_plant_files = os.listdir(not_plant_source)

for img_name in not_plant_files:
    src = os.path.join(not_plant_source, img_name)
    dst = os.path.join('dataset/plant_detector/not_plant', img_name)
    shutil.copy2(src, dst)

print(f"✓ Copied {len(not_plant_files)} 'not plant' images")
print(f"\nFinal dataset/plant_detector/ structure:")
print(f"  plant/: {plant_count} images")
print(f"  not_plant/: {len(not_plant_files)} images")