# Final Project
**Note:** This project is curently in the ideation phase, and details are subject to change.
## Description
This folder of the CIS450 Repository holds the final project for the class, in which a containerized application is developed to be deployed to a cloud-based environment. The application runs a Python Script that demonstrates Computer Vision using the *OpenCV* Python library. <br>

The plan for this project is to develop an application that uses *OpenCV* to capture an image from the user's webcam, determine the emotions being shown from the user's face, and colorize the image based on the recogized emotion. <br>
### Examples of the application's intended effects based on each emotion
- Colorize the image to Yellow if the user appears to be happy
- Colorize the image to Blue if the user appears to be sad
- Colorize the image to Red if the user appears to be angry
- Colorize the image to Green if the user appears to be disgusted
- Colorize the image to Purple if the user appears to be fearful
- Colorize the image to Orange if the user appears to be surprised
- Colorize the image to Grey if the user appears to have a neutral facial expression

### Restrictions
Due to the limited resource constraints of the project (with the server only providing 512MB of RAM), the program does not perform any real-time continuous proccessing from the video feed of the user's webcam. The user is instructed to snap an image, which will be sent once to the server, and will return the resulting image after processing. The application will only accept one request at a time, and will deny any incoming requests until the application finishes processing and returns an altered image file back to the client. The application will also not support a queue-based system. The Web-UI will inform users when the server is ready to recieve requests, and when it is busy.

## Design

### Frontend
The Web-UI will be designed to look vibrant and attractive, with graphical elements and design harkening back to the design language often used in late 2000's and early 2010's software (Referred to as 'Frutiger Aero' by the community), such as the UIX of Windows Vista & Windows 7. <br>
On the top of the page, it will feature the name of the project in a stylized font, with a stylish gradient spanning across the top. <br>
At the center of the page, it will contain the following from top to bottom:
- A Status Indicator which tells the users when the service is ready to recieve input from clients (highlighted in green), and when it is currently busy with another job (highlighted in red).
- A live camera feed from the user's webcam.
- A large submit button which, when pressed, takes a still frame from the live camera feed at the time the button was pressed. That photo will then be submitted to the appropriate API endpoint, and it will then use the image that the server recieves for proccessing.
- A frame containing the resulting photo. Initially, this frame will be blank upon visiting the Web-UI until the client recieves an image from the server after processing the user's request. 

### Backend
Initally, the project was planned to use the [Deepface](https://github.com/serengil/deepface) Python library, as an all-in-one solution for the Emotion Proccessor. There is a GitHub Repository named *Facial-Emotion-Recognition-using-OpenCV-and-Deepface* by manish-9245 that would've been referenced during development. However, despite the claims of the library being lightweight, there is still concerns with the library being too resource intensive, given the hardware restrains for the server it will be running on. <br>
Instead, It is using OpenCV's built-in DNN engine, and utilizes two pre-trained Deep-Learning Neural Network models:
- **[YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)** - A lightweight face detection model
- **[Progressive Teacher](https://github.com/opencv/opencv_zoo/tree/main/models/facial_expression_recognition)** - A facial expression recognition model contributed by [Jing Jiang](https://scholar.google.com/citations?user=OCwcfAwAAAAJ&hl=zh-CN)

### AI Usage
The project was heavily assisted by the use of Google Antigravity and Gemini 4 Hydrogen. Development was guided per the `AGENTS.md` and `SPEC.md` file, with instructions to log all changes to a `AGENT_DEV_LOG.md` file. <br>
During development, some conflicts were noted by the AI agent, which determined the changes in the project design. Some of these conflicts were resolved after manually instructing the agent how it should proceed, such as telling the agent to build off of the existing template application located in `template`.<br>
After developing the application, all minor tweaks, fixes, and additions were done manually without any AI assistance. 

## Testing


### Known Issues
While the application is mostly successful, there are known issues with the application.
Some issues that can be fixed:
- Tweak the confidence thresholds for the Emotion Recognition models to recognize facial expressions more consistently and reliably
- Muliple faces in the frame altering emotion recognition results

While this can be improved with more and more testing, it wouldn't be possible to hit a 100% success rate for the following reasons:
- The Variability of Human Expressions: Many expressions can convey differring emotions. Many of them are subtle, such as a lowered brow conveying fustration. But these wide variances are beyond the scope of the emotions defined by the application for the model to recognize.
- The pre-trained Emotion Recognition model used in this project is a rather simple solution, if not a bit limiting. Parhaps a library like 'Deepface' would be more successful at correctly recognizing emotions, or the model that was used would need to be trained more to learn the correct emotions. Either way, it could increase the complexity and potentially the hardware requirements.


# Resources & Lisences
This application uses the following software packages, libraries, and pre-trained models:
- **[Python](https://www.python.org/):** Python Software Foundation License Version 2, Copyright © 2001 Python Software Foundation; All Rights Reserved
- **[Flask](https://palletsprojects.com/p/flask/)**: BSD-3-Clause License
- **[OpenCV](https://opencv.org/)** (`opencv-python-headless`): Apache License, Version 2.0
- **[NumPy](https://numpy.org/)**: BSD-3-Clause License
- **[YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet)** (`face_detection_yunet_2023mar.onnx`): MIT License, Copyright (c) 2020 Shiqi Yu <shiqi.yu@gmail.com>
- **[OpenCV Zoo Facial Expression Recognition Model](https://github.com/opencv/opencv_zoo/tree/main/models/facial_expression_recognition)** (AKA "Progressive Teacher") (`facial_expression_recognition_mobilefacenet_2022july.onnx`): Apache License, Version 2.0, Copyright (c) 2022 Shenzhen Institute of Artificial Intelligence and Robotics for Society