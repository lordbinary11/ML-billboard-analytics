import cv2
from ultralytics import YOLO

# Load YOLOv8 model
model = YOLO("yolov8n.pt")

# Open video file
cap = cv2.VideoCapture("data/highway2.mp4")

# Get video properties for saving output
fps = int(cap.get(cv2.CAP_PROP_FPS))
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Define output video writer
out = cv2.VideoWriter(
    "outputs/video_test/highway_annotated.mp4",
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, height)
)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    # Run YOLOv8 detection
    results = model(frame, verbose=False)

    # Draw annotations
    annotated_frame = results[0].plot()

    # Write to output video
    out.write(annotated_frame)

    # Show in a window
    cv2.imshow("Highway Detection", annotated_frame)

    # Press 'q' to quit early
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
out.release()
cv2.destroyAllWindows()

print("✅ Processing complete. Check outputs/video_test/highway_annotated.mp4")
