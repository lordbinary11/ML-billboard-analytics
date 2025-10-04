import cv2
from ultralytics import YOLO

# Load YOLOv8 model
model = YOLO("yolov8n.pt")  # you can use yolov8s.pt for better accuracy

# Open video file
cap = cv2.VideoCapture("data/highway.mp4")

# Get video properties
fps = int(cap.get(cv2.CAP_PROP_FPS))
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Output writer
out = cv2.VideoWriter(
    "outputs/video_test/highway_counted.mp4",
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, height)
)

# Define counting line (middle of frame horizontally)
line_y = height // 2
vehicle_count = 0
counted_ids = set()

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    # Run YOLOv8 with ByteTrack (tracking=True)
    results = model.track(frame, persist=True, verbose=False)

    # Extract detections
    if results[0].boxes.id is not None:
        boxes = results[0].boxes.xyxy.cpu().numpy()
        ids = results[0].boxes.id.cpu().numpy().astype(int)
        classes = results[0].boxes.cls.cpu().numpy().astype(int)

        for box, track_id, cls in zip(boxes, ids, classes):
            x1, y1, x2, y2 = box.astype(int)
            cx = int((x1 + x2) / 2)
            cy = int((y1 + y2) / 2)

            # Only count vehicles (class IDs: car=2, bus=5, truck=7, motorcycle=3 in COCO)
            if cls in [2, 3, 5, 7]:
                # Draw bounding box + ID
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"ID {track_id}", (x1, y1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                # Draw center point
                cv2.circle(frame, (cx, cy), 4, (0, 0, 255), -1)

                # Check if vehicle crossed the line
                if cy < line_y + 5 and cy > line_y - 5:
                    if track_id not in counted_ids:
                        counted_ids.add(track_id)
                        vehicle_count += 1

    # Draw counting line
    cv2.line(frame, (0, line_y), (width, line_y), (255, 0, 0), 2)
    cv2.putText(frame, f"Count: {vehicle_count}", (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

    # Show live window
    cv2.imshow("Highway Vehicle Counter", frame)

    # Save output
    out.write(frame)

    # Quit with 'q'
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
out.release()
cv2.destroyAllWindows()

print(f"✅ Processing complete. Total Vehicles Counted: {vehicle_count}")
print("Check outputs/video_test/highway_counted.mp4")
