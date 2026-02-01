import tensorflow as tf

model = tf.keras.models.load_model("echo_sign_model.h5")
model.summary()
