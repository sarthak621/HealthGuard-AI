

import numpy as np
import pandas as pd
import os
import glob
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

import tensorflow as tf
from tensorflow.keras import layers, models, Model
from tensorflow.keras.applications import ResNet50
from tensorflow.keras.preprocessing.image import load_img, img_to_array

# -------------------------------
# Pima Indians Diabetes Prediction
# -------------------------------
def train_diabetes_model():
    print('\nTraining Pima Indians Diabetes Model...')
    diabetes_data = pd.read_csv('diabetes.csv')
    
    X = diabetes_data.drop('Outcome', axis=1)
    y = diabetes_data['Outcome']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42)
    rf_model.fit(X_train_scaled, y_train)
    
    y_pred = rf_model.predict(X_test_scaled)
    accuracy = accuracy_score(y_test, y_pred)
    print(f'Diabetes Prediction Accuracy: {accuracy:.2f}')
    
    print('\nClassification Report:')
    print(classification_report(y_test, y_pred))
    
    plt.figure(figsize=(8, 6))
    sns.heatmap(confusion_matrix(y_test, y_pred), annot=True, fmt='d', cmap='Blues')
    plt.title('Confusion Matrix - Diabetes Prediction')
    plt.savefig('diabetes_confusion_matrix.png')
    plt.close()

# -------------------------------
# Heart Disease Prediction
# -------------------------------
def train_heart_disease_model():
    print('\nTraining Heart Disease Model...')
    heart_data = pd.read_csv('heart.csv')
    
    X = heart_data.drop('target', axis=1)
    y = heart_data['target']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    lr_model = LogisticRegression(random_state=42, max_iter=1000)
    lr_model.fit(X_train_scaled, y_train)
    
    y_pred = lr_model.predict(X_test_scaled)
    accuracy = accuracy_score(y_test, y_pred)
    print(f'\nHeart Disease Prediction Accuracy: {accuracy:.2f}')
    
    print('\nClassification Report:')
    print(classification_report(y_test, y_pred))
    
    plt.figure(figsize=(8, 6))
    sns.heatmap(confusion_matrix(y_test, y_pred), annot=True, fmt='d', cmap='Blues')
    plt.title('Confusion Matrix - Heart Disease Prediction')
    plt.savefig('heart_disease_confusion_matrix.png')
    plt.close()

# -------------------------------
# Diabetic Retinopathy Prediction
# -------------------------------
def load_retinopathy_images(path_data):
    classes = ['Healthy', 'Mild DR', 'Moderate DR', 'Severe DR', 'Proliferate DR']
    
    image_paths = []
    labels = []
    
    for idx, cls in enumerate(classes):
        cls_folder = os.path.join(path_data, cls)
        for img_file in glob.glob(os.path.join(cls_folder, '*.png')):
            image_paths.append(img_file)
            labels.append(idx)
    
    images = []
    for img_path in image_paths:
        img = load_img(img_path, target_size=(224, 224))
        img = img_to_array(img) / 255.0
        images.append(img)
    
    return np.array(images), np.array(labels)

# -------------------------------
# Fusion Model
# -------------------------------
def create_fusion_model(pima_shape, image_shape):
    if isinstance(pima_shape, int):
        pima_shape = (pima_shape,)  # ensure it's a tuple
    
    # Pima input
    pima_input = layers.Input(shape=pima_shape, name='pima_input')
    pima_dense = layers.Dense(64, activation='relu')(pima_input)
    pima_dense = layers.Dropout(0.3)(pima_dense)
    
    # Image input
    image_input = layers.Input(shape=image_shape, name='image_input')
    base_model = ResNet50(include_top=False, weights='imagenet', input_tensor=image_input)
    image_features = layers.GlobalAveragePooling2D()(base_model.output)
    image_dense = layers.Dense(64, activation='relu')(image_features)
    image_dense = layers.Dropout(0.3)(image_dense)
    
    # Fusion
    fusion = layers.Concatenate()([pima_dense, image_dense])
    fusion = layers.Dense(32, activation='relu')(fusion)
    fusion = layers.Dropout(0.3)(fusion)
    output = layers.Dense(1, activation='sigmoid')(fusion)
    
    return Model(inputs=[pima_input, image_input], outputs=output)


def train_fusion_model():
    print('\nTraining Multimodal Fusion Model...')
    
    # Load Pima dataset
    diabetes_data = pd.read_csv('diabetes.csv')
    X_pima = diabetes_data.drop('Outcome', axis=1)
    y_pima = diabetes_data['Outcome'].values
    
    # Load images
    Path_data = r'diabetic-retinopathy-dataset'
    X_images, y_images = load_retinopathy_images(Path_data)
    
    # Make dataset sizes match (optional: truncate to min length)
    min_len = min(len(X_pima), len(X_images))
    X_pima = X_pima.iloc[:min_len]
    X_images = X_images[:min_len]
    y_pima = y_pima[:min_len]
    
    # Split
    indices = np.arange(len(X_pima))
    train_idx, test_idx = train_test_split(indices, test_size=0.2, random_state=42)
    
    X_pima_train = X_pima.iloc[train_idx]
    X_pima_test = X_pima.iloc[test_idx]
    X_images_train = X_images[train_idx]
    X_images_test = X_images[test_idx]
    y_train = y_pima[train_idx]
    y_test = y_pima[test_idx]
    
    # Scale Pima features
    scaler = StandardScaler()
    X_pima_train_scaled = scaler.fit_transform(X_pima_train)
    X_pima_test_scaled = scaler.transform(X_pima_test)
    
    # Create and compile model
    fusion_model = create_fusion_model(X_pima_train.shape[1], (224, 224, 3))
    fusion_model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    
    history = fusion_model.fit(
        [X_pima_train_scaled, X_images_train],
        y_train,
        validation_data=([X_pima_test_scaled, X_images_test], y_test),
        epochs=10,
        batch_size=32
    )
    
    # Predict and evaluate
    y_pred = (fusion_model.predict([X_pima_test_scaled, X_images_test]) > 0.5).astype(int)
    
    print('\nFusion Model Results:')
    print(classification_report(y_test, y_pred))
    
    plt.figure(figsize=(8,6))
    sns.heatmap(confusion_matrix(y_test, y_pred), annot=True, fmt='d', cmap='Blues')
    plt.title('Fusion Model Confusion Matrix')
    plt.savefig('fusion_model_confusion_matrix.png')
    plt.close()
    
    # Plot training history
    plt.figure(figsize=(10,4))
    plt.subplot(1,2,1)
    plt.plot(history.history['loss'], label='Train Loss')
    plt.plot(history.history['val_loss'], label='Val Loss')
    plt.title('Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.legend()
    
    plt.subplot(1,2,2)
    plt.plot(history.history['accuracy'], label='Train Acc')
    plt.plot(history.history['val_accuracy'], label='Val Acc')
    plt.title('Accuracy')
    plt.xlabel('Epoch')
    plt.ylabel('Accuracy')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig('fusion_model_training_history.png')
    plt.close()

# -------------------------------
# Main
# -------------------------------
def main():
    print('Medical Prediction Models - Training and Evaluation')
    print('='*50)
    
    train_diabetes_model()
    train_heart_disease_model()
    train_fusion_model()
    
if __name__ == '__main__':
    main()
