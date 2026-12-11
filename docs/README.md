# Instructions for files in OG-PHL/docs
The files in this directory `OG-PHL/docs/` include images and all the files necessary for rendering the Jupyter Book documentation. The calibration chapters' tables and figures are written from the packaged parameters and the solved baseline by `create_doc_tables.py` and `create_doc_figures.py` (each given the baseline's output folder), with the fiscal-path figure from `../scripts/plot_fiscal_paths.py`; rerun them after any change to the packaged parameters. One image [`OG-PHL_logo_gitfig.png`](OG-PHL_logo_gitfig.png) is only used for the GitHub social preview image. GitHub suggests that this image should be 1280x640px for best display. We do the following to resize the image.

1. Open the image in Adobe Photoshop: **File** > **Open**
2. Open the **Image Size** dialogue:
3. Adjust the canvas size: **Image** > **Canvas Size**. If the image is taller than the optimal 1280x640px GitHub size, first adjust the canvas size. We have to add some width. So here adjust the width to 2530px [`(1265 / 640) * 1280`] and keep the height at 1265px.
4. Adjust the image size: **Image** > **Image Size**. Now adjust the image size to the GitHub optimal 1280x640px. The dimesions will be correct and nothing will be stretched.
5. Save the image as [`OG-PHL_logo_gitfig.png`](OG-PHL_logo_gitfig.png).
6. Upload the image [`OG-PHL_logo_gitfig.png`](OG-PHL_logo_gitfig.png) as the GitHub social preview image by clicking on the [**Settings**](https://github.com/EAPD-DRB/OG-PHL/settings) button in the upper-right of the main page of the repository and uploading the formatted image [`OG-PHL_logo_gitfig.png`](OG-PHL_logo_gitfig.png) in the **Social preview** section.
