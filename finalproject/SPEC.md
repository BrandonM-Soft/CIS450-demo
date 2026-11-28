# Emotion Recognition Web Application — Specification

## Objective

Develop an application that uses the *OpenCV* and *DeepFace* Python packages to capture an image from the user's webcam, determine the emotions being shown from the user's face, alter the image based on the analysis, and send the resulting image back to the user.<br>
The application will host a web server, allowing users to interact with the application through a web interface.

### Examples of the Application's Functionality
- Altering the colors of the image to appear more vivid if the user appears to be smiling or happy.
- Lowering the saturation of the image if a person appears to be frowning or sad.
- Increasing the contrast of the image if a person appears to be upset or angry.
- No changes are made if the user appears to have a neutral expression, which is determined if the facial recognition values are all below a pre-defined threshold.

## References
Within the local folder, there are two sample projects you can use either as a base or for reference:
- A Python program demonstrating the emotion recognition achieved by using *OpenCV* and *Deepface*. It is located in the `emotion` folder.
- A Template for a Docker application running a Python program that uses *OpenCV*. It recieves an image from the client, performs image detection, and sends the resulting image back to the user. Users interact with the application through a Web-UI hosted by *Flask*. It is located within the `template` folder.

## Technical Requirements

- The application must be able to be containerized in a Docker container for deployment.
- The *OpenCV* and *Deepface* Python packages must be used for the project.
- The application must be able to function under 512 MB of RAM.

## Basic Web-UI Layout
The following is a list of neccessary elements to be displayed on the Web Interface of the Application, arranged from top to bottom:
- The Title of the Project.
- A Status Indicator which tells the users when the service is ready to recieve input from clients (highlighted in green), and when it is currently busy with another job (highlighted in red).
- A live camera feed from the user's webcam.
- A large button which captures the current frame of the webcam and submits it for analysis.
- A frame containing the resulting photo. Initially, this frame will be blank upon visiting the Web-UI until the client recieves an image from the server after processing the user's request. 