# View Help
python .\uvc_decode.py -h

# ISOC Video Mode
python .\uvc_decode.py -input .\mjpeg-uvc-isoc.pcapng -video 123.mjpeg

# ISOC Image Mode
python .\uvc_decode.py -input .\mjpeg-uvc-isoc.pcapng -image jpg

# BULK Video Mode
python .\uvc_decode.py -input .\mjpeg-uvc-bulk.pcapng -video 234.mjpeg

# BULK Image Mode
python .\uvc_decode.py -input .\mjpeg-uvc-bulk.pcapng -image jpg