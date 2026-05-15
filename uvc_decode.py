import dpkt
import os
import argparse
import zlib


URB_HEADER_MIN_LEN = 16

# =========================
# --input xxx.xxx Input file name xxx.xxx.
# --video xxx.xxxx Video output mode, out file name:xxx.xxx.
# --image xxx     Image output mode, File extension .xxx,
# --video --image Can only set one.
# =========================
parser = argparse.ArgumentParser(description="Extract frames from USBPcap pcapng")
parser.add_argument("-input", help="Input pcapng file (USBPcap)")
parser.add_argument("-video", help="Output Video Mode VIDEO:Out file name. --video --image Can only set one.")
parser.add_argument("-image", help="Output Image Mode IMAGE:Out File extension. --video --image Can only set one.")
args = parser.parse_args()

frame_cnt = 0
frame_buf = b''
last_frame_id = None
save_video_mode = 0  
file_ext = ".bin"
file_name = "video.bin"
video_f = None

PCAPNG = args.input
VIDEONAME = args.video
IMAGENAME = args.image
OUTDIR = "uvc_frames"

if VIDEONAME != None:
    video_f = open(VIDEONAME, "wb")
    save_video_mode = 1

if IMAGENAME != None:
    save_video_mode = 0

os.makedirs(OUTDIR, exist_ok=True)

def flush_frame():
    global frame_buf, frame_cnt, save_video_mode
    if save_video_mode == 0:
        fname = f"{OUTDIR}/frame_{frame_cnt:05d}.{IMAGENAME}"
        with open(fname, "wb") as f:
            f.write(frame_buf)
            f.close()
    if save_video_mode == 1:
        video_f.write(frame_buf)
    frame_cnt += 1
    crc32 = zlib.crc32(frame_buf)
    print(f"[+] Frame {frame_cnt}, size={len(frame_buf)}, crc32={hex(crc32)}")
    return True

with open(PCAPNG, "rb") as f:
    pcap = dpkt.pcapng.Reader(f)

    for ts, buf in pcap:
        data = bytes(buf)
        if len(data) <= URB_HEADER_MIN_LEN:
            continue
        urb_function = data[14] | (data[15]<<8) 
        pseudoheader_len = data[0] | (data[1]<<8) 
        if urb_function == 0x000A:
        # ISOC
            packets = data[31] | (data[32]<<8) | (data[33]<<16) | (data[34]<<16)
            if packets == 0:
                continue
            for i in range(packets):
                packet_info = data[39+i*12:39+i*12+12]
                packet_data_offset = packet_info[0] | (packet_info[1]<<8) | (packet_info[2]<<16) | (packet_info[3]<<16)
                packet_data_length = packet_info[4] | (packet_info[5]<<8) | (packet_info[6]<<16) | (packet_info[7]<<16)
                packet_data_status = packet_info[8] | (packet_info[9]<<8) | (packet_info[10]<<16) | (packet_info[11]<<16)
                if packet_data_length>0:
                    payload = data[packet_data_offset+pseudoheader_len:packet_data_offset+pseudoheader_len+packet_data_length]

                    hdr_len = payload[0]
                    if hdr_len < 2 or hdr_len >= len(payload):
                        continue

                    bm_header = payload[1]
                    frame_id = bm_header & 0x01
                    eof = (bm_header >> 1) & 0x01

                    payload = payload[hdr_len:]

                    if last_frame_id is None:
                        last_frame_id = frame_id

                    if frame_id != last_frame_id:
                        if frame_buf:
                            print("[!] Drop incomplete frame")
                        frame_buf = b''
                        last_frame_id = frame_id

                    frame_buf += payload

                    if eof:
                        if not flush_frame():
                            print("[!] Broken Frame at EOF")
                        frame_buf = b''
        if urb_function == 0x0009:
        # BULK
            payload = data[pseudoheader_len:]
            if len(payload) < 3:
                continue

            hdr_len = payload[0]
            if hdr_len < 2 or hdr_len >= len(payload):
                continue

            bm_header = payload[1]
            frame_id = bm_header & 0x01
            eof = (bm_header >> 1) & 0x01

            payload = payload[hdr_len:]

            if last_frame_id is None:
                last_frame_id = frame_id

            if frame_id != last_frame_id:
                if frame_buf:
                    print("[!] Drop incomplete frame")
                frame_buf = b''
                last_frame_id = frame_id

            frame_buf += payload

            if eof:
                if not flush_frame():
                    print("[!] Broken Frame at EOF")
                frame_buf = b''
    if frame_buf:
        flush_frame()

    if video_f != None:
        video_f.close()
    print(f"\nDone. Total UVC frames: {frame_cnt}")
