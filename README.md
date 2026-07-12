# Face_on_turtlesim 🐢🎨

A ROS2 package that takes an image, processes it to find its contours using OpenCV, and draws it on the Turtlesim canvas using a custom node with a Proportional (P) Controller.

## Features
- **OpenCV Integration**: Processes input images using bilateral filtering, Canny edge detection, and Ramer-Douglas-Peucker simplification.
- **Turtlesim Drawing**: A custom ROS2 node (`drawer_node`) that controls the turtle to draw the extracted contours.
- **Parameterizable**: Configure Canny thresholds, drawing speed (via P-controller gains in the code), pen color, and pen width.

## Prerequisites
- ROS 2 (tested on Jazzy)
- Python 3
- OpenCV (`cv2`)
- `turtlesim` package

## Installation & Build

Clone this repository into your ROS2 workspace `src` directory, and build it using `colcon`:

```bash
cd ~/your_ros2_ws/src
# Clone the repo here

cd ~/your_ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select Face_on_turtlesim --symlink-install
```

## Usage

Source your workspace and launch the `draw.launch.py` file, providing the absolute path to your image:

```bash
source install/setup.bash
ros2 launch Face_on_turtlesim draw.launch.py image_path:=/absolute/path/to/your/image.png
```

### Additional Parameters
You can also tweak the drawing parameters:
- `pen_r`, `pen_g`, `pen_b`: RGB color values (0-255).
- `pen_width`: Width of the pen.
- `canny_low`, `canny_high`: Thresholds for the Canny edge detector.
- `epsilon_factor`: Controls contour simplification (smaller = more detail).

Example:
```bash
ros2 launch Face_on_turtlesim draw.launch.py \
  image_path:=/absolute/path/to/image.png \
  canny_low:=50 canny_high:=150 epsilon_factor:=0.005
```

## 📸 What Kind of Photo Should I Use?

Currently, the image processing pipeline relies on standard Canny edge detection. To get the best results on Turtlesim, you should provide:
- **Line Art or Sketches**: Pure black and white line drawings work flawlessly.
- **High Contrast Images**: Images with strong, distinct edges and very little background noise.
- **Simple Backgrounds**: Cluttered backgrounds will result in a messy web of lines being drawn.
- **Vector Graphics (exported as PNG/JPG)**: Icons or stencils are great choices.

**What NOT to use (for now):**
- Real-life portraits or selfies with complex backgrounds. The simple edge detector will pick up every single wrinkle, shadow, and background element, resulting in an unrecognizable scribble.

---

## 🤝 Call for Contributions: OpenCV Image Processing

Are you an OpenCV wizard? **We need your help!** 🪄

We want to make this package capable of taking **any real-life photo (especially human faces)**, automatically detecting the face, isolating it, and converting it into a clean, high-contrast line-art sketch *before* feeding it to the contour extractor.

**Areas where you can contribute to `image_processor.py`:**
- **Face Detection & Cropping**: Integrate Haar Cascades (`haarcascade_frontalface_default.xml`), MediaPipe, or DNN modules to automatically locate and crop faces.
- **Image-to-Sketch Conversion**: Implement techniques like Color-Dodge blending, adaptive thresholding, or morphological operations to turn a cropped photo into a clean pencil sketch.
- **Background Removal**: Techniques to ignore noisy backgrounds.
- **Live Previews**: Implementing a non-blocking `cv2.imshow` or a lightweight viewer to show the processed line-art while the turtle draws it.

If you have ideas or code to improve the image processing pipeline, please open a Pull Request! Let's make the turtle draw some realistic portraits.
