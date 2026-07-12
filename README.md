# Face_on_turtlesim 🐢🎨

A ROS2 package that takes an image, processes it to find its contours using OpenCV, and draws it on the Turtlesim canvas using a custom node with a Proportional (P) Controller.

## Features
- **OpenCV Integration**: Processes input images using bilateral filtering, Canny edge detection, and Ramer-Douglas-Peucker simplification.
- **Turtlesim Drawing**: A custom ROS2 node (`drawer_node`) that controls the turtle to draw the extracted contours.
- **Parameterizable**: Configure Canny thresholds, drawing speed (via P-controller gains in the code), pen color, and pen width.

## Project Structure
```text
Face_on_turtlesim/
├── Face_on_turtlesim/       # Python module directory
│   ├── __init__.py
│   ├── drawer_node.py       # ROS2 node with P-controller & state machine
│   └── image_processor.py   # OpenCV image processing pipeline
├── launch/                  
│   └── draw.launch.py       # Launch file for Turtlesim & Drawer node
├── resource/
│   └── Face_on_turtlesim    # Ament resource marker
├── package.xml              # Package dependencies
├── setup.cfg
└── setup.py                 # Build configuration and entry points
```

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

### 💡 Recommended Parameters for Portraits
If you are trying to draw a portrait or a face, the default parameters might capture too much noise. Try using the following parameters for cleaner facial contours:

```bash
ros2 launch Face_on_turtlesim draw.launch.py \
  image_path:=/absolute/path/to/portrait.png \
  canny_low:=100 canny_high:=200 epsilon_factor:=0.01
```

### Additional Parameters
You can also tweak other drawing parameters:
- `pen_r`, `pen_g`, `pen_b`: RGB color values (0-255).
- `pen_width`: Width of the pen.

## 🖼️ Sample Outputs

Check out some examples of what this package can draw on Turtlesim:

| Face Portrait | Smile Emoji |
| :---: | :---: |
| ![Face Drawing](docs/images/face_sample.jpg) | ![Smile Drawing](docs/images/smile_sample.jpg) |

| Scream Emoji | Detailed Portrait |
| :---: | :---: |
| ![Scream Drawing](docs/images/scream_sample.jpg) | ![Portrait Drawing](docs/images/portrait_sample.jpg) |

## 📸 What Kind of Photo Should I Use?

Currently, the image processing pipeline relies on standard Canny edge detection. To get the best results on Turtlesim, you should provide:
- **Line Art or Sketches**: Pure black and white line drawings work flawlessly.
- **High Contrast Images**: Images with strong, distinct edges and very little background noise.
- **Simple Backgrounds**: Cluttered backgrounds will result in a messy web of lines being drawn.
- **Vector Graphics (exported as PNG/JPG)**: Icons or stencils are great choices.

**What NOT to use (for now):**
- Real-life portraits or selfies with complex backgrounds. The simple edge detector will pick up every single wrinkle, shadow, and background element, resulting in an unrecognizable scribble.

---

## 🤝 Call for Contributions & Improvements

This package is a great starting point, but there are several areas where it can be improved. We welcome Pull Requests! 🪄

### 🐢 Navigation & Control Improvements
- **Advanced PID Controller**: Currently, the turtle uses only a Proportional (P) controller and vibrates a lot when reaching targets. Implementing a full PID (Proportional-Integral-Derivative) controller would make movements much smoother.
- **Multi-Turtle Drawing**: The node currently struggles to draw multiple images at the same time. Support for spawning and orchestrating multiple turtles simultaneously would speed up drawing and allow for multi-color artworks.

### 🖼️ Image Processing (OpenCV) Improvements
- **Face Detection & Cropping**: Integrate Haar Cascades, MediaPipe, or DNN modules to automatically locate and crop faces before drawing.
- **Handling Dark Areas & Thick Lines**: The Canny edge detector currently struggles with very dark areas or thick lines, often drawing double lines (inner and outer edges). Better thresholding or skeletonization techniques are needed.
- **Live Preview Window**: Add a separate, non-blocking window (e.g., using a lightweight GUI or properly threaded OpenCV window) that shows the user exactly what is being drawn in real-time.
- **Background Removal**: Techniques to automatically ignore noisy backgrounds in standard photos.

If you have ideas or code to improve the pipeline or the controller, please open a Pull Request! Let's make the turtle draw some realistic portraits smoothly.
