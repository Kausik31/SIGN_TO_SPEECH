import tensorflow as tf
import os

# Load your model
model_path = 'echo_sign_model.h5'

if os.path.exists(model_path):
    # Load the model
    model = tf.keras.models.load_model(model_path)
    
    # In Keras 3, saving to a folder automatically uses the SavedModel-style 
    # if you don't provide an extension, or you can use .keras
    model.save('echo_sign_model_v2.keras')
    
    # Also export as a standard directory for the converter
    model.save('exported_model_dir') 
    
    print("--- SUCCESS ---")
    print("Model saved as 'echo_sign_model_v2.keras' and folder 'exported_model_dir'")
else:
    print(f"Error: {model_path} not found.")