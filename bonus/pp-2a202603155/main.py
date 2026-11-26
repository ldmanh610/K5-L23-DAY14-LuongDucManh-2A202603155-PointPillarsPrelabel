import base64
import json
import math
import numpy as np

from vf_pp.core import Config, Detector, VF_NAMES


_LOG1P_50 = math.log1p(50.0)


def _gray_to_intensity(gray: np.ndarray) -> np.ndarray:
    """Invert vf_common.intensity_gray(value) -> approximate raw intensity."""
    g = gray.astype(np.float32)
    t = np.clip((g - 40.0) / 215.0, 0.0, 1.0)
    inten = np.expm1(t * _LOG1P_50)
    inten[g <= 40.0] = 0.0
    return inten.astype(np.float32)


def parse_pcd(raw_bytes: bytes) -> np.ndarray:
    """Parse binary or ASCII PCD bytes into float32 (N, 4) [x, y, z, intensity]."""
    marker_bin = b"\nDATA binary\n"
    marker_asc = b"\nDATA ascii\n"

    idx = raw_bytes.find(marker_bin)
    if idx != -1:
        data_mode = "binary"
        header_bytes = raw_bytes[:idx]
        payload = raw_bytes[idx + len(marker_bin):]
    else:
        idx = raw_bytes.find(marker_asc)
        if idx == -1:
            # Handle CRLF line endings
            marker_bin_cr = b"\r\nDATA binary\r\n"
            marker_asc_cr = b"\r\nDATA ascii\r\n"
            idx = raw_bytes.find(marker_bin_cr)
            if idx != -1:
                data_mode = "binary"
                header_bytes = raw_bytes[:idx]
                payload = raw_bytes[idx + len(marker_bin_cr):]
            else:
                idx = raw_bytes.find(marker_asc_cr)
                if idx == -1:
                    raise ValueError("Unsupported PCD format: missing DATA binary/ascii header")
                data_mode = "ascii"
                header_bytes = raw_bytes[:idx]
                payload = raw_bytes[idx + len(marker_asc_cr):]
        else:
            data_mode = "ascii"
            header_bytes = raw_bytes[:idx]
            payload = raw_bytes[idx + len(marker_asc):]

    fields = []
    sizes = []
    types = []
    counts = []
    n_points = 0

    for line in header_bytes.decode("ascii", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        key = parts[0].upper()
        if key == "FIELDS":
            fields = parts[1:]
        elif key == "SIZE":
            sizes = [int(x) for x in parts[1:]]
        elif key == "TYPE":
            types = parts[1:]
        elif key == "COUNT":
            counts = [int(x) for x in parts[1:]]
        elif key == "POINTS":
            n_points = int(parts[1])

    if not counts:
        counts = [1] * len(fields)

    if data_mode == "binary":
        type_map = {
            ("F", 4): "<f4",
            ("F", 8): "<f8",
            ("U", 1): "<u1",
            ("U", 2): "<u2",
            ("U", 4): "<u4",
            ("I", 1): "<i1",
            ("I", 2): "<i2",
            ("I", 4): "<i4",
        }
        dt_fields = []
        for f, s, t, c in zip(fields, sizes, types, counts):
            fmt = type_map[(t.upper(), s)]
            if c == 1:
                dt_fields.append((f, fmt))
            else:
                dt_fields.append((f, fmt, (c,)))
        dtype = np.dtype(dt_fields)
        n_avail = len(payload) // dtype.itemsize
        n_use = min(n_points, n_avail) if n_points > 0 else n_avail
        arr = np.frombuffer(payload, dtype=dtype, count=n_use)

        out = np.zeros((n_use, 4), dtype=np.float32)
        out[:, 0] = arr["x"].astype(np.float32)
        out[:, 1] = arr["y"].astype(np.float32)
        out[:, 2] = arr["z"].astype(np.float32)
        if "intensity" in fields:
            out[:, 3] = arr["intensity"].astype(np.float32)
        elif "rgb" in fields:
            rgb_u32 = arr["rgb"].view(np.uint32) if arr["rgb"].dtype != np.uint32 else arr["rgb"]
            gray = rgb_u32 & 0xFF
            out[:, 3] = _gray_to_intensity(gray)
        return out

    # ASCII fallback
    rows = []
    fidx = {f: i for i, f in enumerate(fields)}
    for line in payload.decode("ascii", errors="ignore").splitlines():
        parts = line.strip().split()
        if len(parts) < 3:
            continue
        x = float(parts[fidx["x"]])
        y = float(parts[fidx["y"]])
        z = float(parts[fidx["z"]])
        if "intensity" in fidx:
            inten = float(parts[fidx["intensity"]])
        elif "rgb" in fidx:
            g = int(float(parts[fidx["rgb"]])) & 0xFF
            inten = float(_gray_to_intensity(np.array([g]))[0])
        else:
            inten = 0.0
        rows.append((x, y, z, inten))
    return np.array(rows, dtype=np.float32) if rows else np.zeros((0, 4), dtype=np.float32)


def init_context(context):
    context.logger.info("Init PointPillars detector...")
    context.user_data.detector = Detector(Config())
    context.logger.info("PointPillars detector ready.")


def handler(context, event):
    body = event.body if isinstance(event.body, dict) else json.loads(event.body)
    raw_pcd = base64.b64decode(body["image"])
    points = parse_pcd(raw_pcd)

    threshold = body.get("threshold")
    score_thr = float(threshold) if threshold is not None else 0.1

    boxes = context.user_data.detector.detect(points)
    results = []
    for b in boxes:
        if float(b["score"]) < score_thr:
            continue
        label_name = VF_NAMES.get(b["label"], str(b["label"]))
        results.append({
            "type": "cuboid",
            "label": label_name,
            "confidence": f"{float(b['score']):.4f}",
            "points": [
                float(b["x"]), float(b["y"]), float(b["z"]),
                0.0, 0.0, float(b["yaw"]),
                float(b["length"]), float(b["width"]), float(b["height"]),
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            ],
        })

    return context.Response(
        body=json.dumps(results),
        headers={},
        content_type="application/json",
        status_code=200,
    )
