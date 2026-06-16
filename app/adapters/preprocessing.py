import cv2


def preprocess_image(image_path):

    image = cv2.imread(image_path)

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    denoised = cv2.fastNlMeansDenoising(gray)

    resized = cv2.resize(
        denoised,
        None,
        fx=1.5,
        fy=1.5
    )

    return resized, resized.shape[0]