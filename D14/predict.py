# predict.py

import numpy as np
import joblib
import tensorflow as tf

# === Configurable Paths ===
SCALER_PATH = "standard_scaler.save"
MODEL_PATH = "insider_dcnn_model.h5"

# === Load the Scaler and Model ===
scaler = joblib.load(SCALER_PATH)
model = tf.keras.models.load_model(MODEL_PATH)

user_input = [1270,9,2,8,1,7,20.114097525307308,0]

# Convert to numpy array and scale
input_array = np.array(user_input).reshape(1, -1)
input_scaled = scaler.transform(input_array)
input_scaled = input_scaled.reshape((1, input_scaled.shape[1], 1))  # reshape for CNN

# === Make Prediction ===
prediction = model.predict(input_scaled)
predicted_class = int(prediction[0][0] > 0.5)

# === Output ===
print(f"Predicted probability of insider threat: {prediction[0][0]:.4f}")
print(f"Classified as: {'Insider Threat' if predicted_class == 1 else 'Normal User'}")
