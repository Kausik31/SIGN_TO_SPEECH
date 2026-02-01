import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import GRU, Dense, Dropout, Masking
from sklearn.model_selection import train_test_split

# 1. LOAD AND PREPROCESS
def prepare_data(csv_path):
    df = pd.read_csv(csv_path)
    actions = df['word'].unique()
    label_map = {label:num for num, label in enumerate(actions)}
    
    X, y = [], []
    # Group by word and video_id to keep sequences together
    for (word, vid), group in df.groupby(['word', 'video_id']):
        # Extract only the 63 coordinate columns
        X.append(group.iloc[:, 3:].values)
        y.append(label_map[word])
        
    return np.array(X), tf.keras.utils.to_categorical(y).astype(int), actions

X, y, actions = prepare_data('sign_dataset.csv')
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.1)

# 2. DEFINE THE GRU MODEL
model = Sequential([
    # Masking ignores "0" frames if any videos were shorter than 30 frames
    Masking(mask_value=0.0, input_shape=(30, 63)),
    GRU(64, return_sequences=True, activation='relu'),
    GRU(128, return_sequences=False, activation='relu'),
    Dense(64, activation='relu'),
    Dense(len(actions), activation='softmax')
])

model.compile(optimizer='Adam', loss='categorical_crossentropy', metrics=['accuracy'])

# 3. TRAIN
model.fit(X_train, y_train, epochs=100, batch_size=16, validation_data=(X_test, y_test))

# 4. SAVE
model.save('echo_sign_model.h5')
print("Model trained and saved as echo_sign_model.h5")