import cv2
import os
from mrcnn.config import Config
from mrcnn import model as modellib, utils
import matplotlib.pyplot as plt
import random
import colorsys
from matplotlib import patches,  lines
import numpy as np
from skimage.measure import find_contours
from matplotlib.patches import Polygon
import scipy.io as scio

class BalloonConfig(Config):
    """Configuration for training on the toy  dataset.
    Derives from the base Config class and overrides some values.
    """
    # Give the configuration a recognizable name
    NAME = "balloon"

    # We use a GPU with 12GB memory, which can fit two images.
    # Adjust down if you use a smaller GPU.
    IMAGES_PER_GPU = 1

    # Number of classes (including background)
    NUM_CLASSES = 1 + 1  # Background + balloon

    # Skip detections with < 90% confidence
    DETECTION_MIN_CONFIDENCE = 0.1

def random_colors(N, bright=True):
    """
    Generate random colors.
    To get visually distinct colors, generate them in HSV space then
    convert to RGB.
    """
    brightness = 1.0 if bright else 0.7
    hsv = [(i / N, 1, brightness) for i in range(N)]
    colors = list(map(lambda c: colorsys.hsv_to_rgb(*c), hsv))
    random.shuffle(colors)
    return colors

def apply_mask(image, mask, color, alpha=0.5):
    """Apply the given mask to the image.
    """
    for c in range(3):
        image[:, :, c] = np.where(mask == 1,
                                  image[:, :, c] *
                                  (1 - alpha) + alpha * color[c] * 255,
                                  image[:, :, c])
    return image

def mydisplay_instances(output_dir, image, boxes, masks, class_ids, class_names,
                      scores=None, title="",
                      figsize=(16, 16), ax=None,
                      show_mask=True, show_bbox=True,
                      colors=None, captions=None):
    savedir = output_dir
    # Number of instances
    N = boxes.shape[0]
    if not N:
        print("\n*** No instances to display *** \n")
    else:
        assert boxes.shape[0] == masks.shape[-1] == class_ids.shape[0]

    # If no axis is passed, create one and automatically call show()
    auto_show = False
    if not ax:
        _, ax = plt.subplots(1, figsize=figsize)
        auto_show = True

    # Generate random colors
    colors = colors or random_colors(N)

    # Show area outside image boundaries.
    height, width = image.shape[:2]
    ax.set_ylim(height + 10, -10)
    ax.set_xlim(-10, width + 10)
    ax.axis('off')
    ax.set_title(title)

    masked_image = image.astype(np.uint32).copy()
    for i in range(N):
        color = colors[i]

        # Bounding box
        if not np.any(boxes[i]):
            # Skip this instance. Has no bbox. Likely lost in image cropping.
            continue
        y1, x1, y2, x2 = boxes[i]
        if show_bbox:
            p = patches.Rectangle((x1, y1), x2 - x1, y2 - y1, linewidth=2,
                                alpha=0.7, linestyle="dashed",
                                edgecolor=color, facecolor='none')
            ax.add_patch(p)

        # Label
        if not captions:
            class_id = class_ids[i]
            score = scores[i] if scores is not None else None
            label = class_names[class_id]
            caption = "{} {:.3f}".format(label, score) if score else label
        else:
            caption = captions[i]
        ax.text(x1, y1 + 8, caption,
                color='w', size=11, backgroundcolor="none")

        # Mask
        mask = masks[:, :, i]
        if show_mask:
            masked_image = apply_mask(masked_image, mask, color)

        # Mask Polygon
        # Pad to ensure proper polygons for masks that touch image edges.
        padded_mask = np.zeros(
            (mask.shape[0] + 2, mask.shape[1] + 2), dtype=np.uint8)
        padded_mask[1:-1, 1:-1] = mask
        contours = find_contours(padded_mask, 0.5)
        for verts in contours:
            # Subtract the padding and flip (y, x) to (x, y)
            verts = np.fliplr(verts) - 1
            p = Polygon(verts, facecolor="none", edgecolor=color)
            ax.add_patch(p)
    ax.imshow(masked_image.astype(np.uint8))
    if auto_show:
        plt.savefig(savedir)
        # plt.show()

if __name__ == '__main__':
    modelpath = './mask_rcnn_balloon_0020.h5'
    # modelpath = './mask_rcnn_forvideo.h5'
    matpath = './somaseg_MaskRCNN_paras.mat'
    data = scio.loadmat(matpath)
    imgcollationpath = str(data["imgcollectionpath"])[2:-2]
    resultcollectionpath = str(data["resultcollectionpath"])[2:-2]

    config = BalloonConfig()
    model = modellib.MaskRCNN(mode="inference", config=config, model_dir = 'logs')
    model.load_weights(modelpath, by_name=True)

    inputpath = imgcollationpath
    outputpath = resultcollectionpath
    filenames = os.listdir(inputpath)
    image = []
    for name in filenames:
        if os.path.splitext(name)[1] == '.jpg':
            imagepath = os.path.join(inputpath,name)
            outputpathtmp = os.path.join(outputpath,name)
            imagetmp = cv2.imread(imagepath)
            image.append(imagetmp)

    class_names = ['BG', 'neuron']
    MaskRCNN_result = []
    for im in image:
        result = model.detect([im])
        MaskRCNN_result.append(result)
        # mydisplay_instances(savedir, im, result[0]['rois'], result[0]['masks'], result[0]['class_ids'], class_names,
        #                   scores=result[0]['scores'], title="",
        #                   figsize=(16, 16), ax=None,
        #                   show_mask=True, show_bbox=True,
        #                   colors=None, captions=None)


    MaskRCNN_result_path = outputpath + '/MaskRCNN_result.mat'
    scio.savemat(MaskRCNN_result_path, {'MaskRCNN_result': MaskRCNN_result})
    print('finished!')