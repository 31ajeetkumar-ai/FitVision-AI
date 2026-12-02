"""
FitVision AI - Pose Estimator

Thin wrapper around MediaPipe Pose (BlazePose). This is the pre-trained
computer-vision model in the pipeline - it is NOT trained by us.
It gives 33 body landmarks per frame with (x, y, z, visibility).
"""
import cv2
import mediapipe as mp

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# Landmark name -> MediaPipe PoseLandmark enum index, for the joints we need
LANDMARK_MAP = {
    "left_shoulder": mp_pose.PoseLandmark.LEFT_SHOULDER,
    "right_shoulder": mp_pose.PoseLandmark.RIGHT_SHOULDER,
    "left_elbow": mp_pose.PoseLandmark.LEFT_ELBOW,
    "right_elbow": mp_pose.PoseLandmark.RIGHT_ELBOW,
    "left_wrist": mp_pose.PoseLandmark.LEFT_WRIST,
    "right_wrist": mp_pose.PoseLandmark.RIGHT_WRIST,
    "left_hip": mp_pose.PoseLandmark.LEFT_HIP,
    "right_hip": mp_pose.PoseLandmark.RIGHT_HIP,
    "left_knee": mp_pose.PoseLandmark.LEFT_KNEE,
    "right_knee": mp_pose.PoseLandmark.RIGHT_KNEE,
    "left_ankle": mp_pose.PoseLandmark.LEFT_ANKLE,
    "right_ankle": mp_pose.PoseLandmark.RIGHT_ANKLE,
}


class PoseEstimator:
    """Wraps a MediaPipe Pose instance for streaming frame-by-frame inference."""

    def __init__(self, min_detection_confidence=0.6, min_tracking_confidence=0.6):
        self.pose = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

    def process(self, frame_bgr):
        """
        Run pose estimation on a single BGR frame (as returned by OpenCV).
        Returns (annotated_frame_bgr, landmarks_dict or None).
        landmarks_dict maps friendly joint names -> (x, y, z, visibility) in
        normalized image coordinates (0-1).
        """
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        frame_rgb.flags.writeable = False
        results = self.pose.process(frame_rgb)
        frame_rgb.flags.writeable = True

        annotated = frame_bgr.copy()
        landmarks_dict = None

        if results.pose_landmarks:
            mp_drawing.draw_landmarks(
                annotated,
                results.pose_landmarks,
                mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style(),
            )
            landmarks_dict = {}
            for name, idx in LANDMARK_MAP.items():
                lm = results.pose_landmarks.landmark[idx]
                landmarks_dict[name] = (lm.x, lm.y, lm.z, lm.visibility)

        return annotated, landmarks_dict

    def close(self):
        self.pose.close()
