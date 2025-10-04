from ultralytics import YOLO

# Load YOLOv8 model (Nano version = lightest)
model = YOLO("yolov8n.pt")

# Run inference on an image
#results = model("data/highway.jpg", save=True, project="outputs", name="image_test")

#Run inference on a video
results = model("data/highway.mp4", save=True, project="outputs", name="video_test")

print("✅ Inference complete. Check the outputs/ folder for saved results.")
