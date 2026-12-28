// SPDX-License-Identifier: GPL-2.0-or-later
export function hitTest(rect, x, y) {
    const rawX = x - rect.x;
    const rawY = y - rect.y;
    const margin = 6;
    if (rawX < -margin || rawY < -margin ||
        rawX >= rect.width + margin || rawY >= rect.height + margin)
        return null;
    const rx = Math.max(0, Math.min(rect.width - 1, rawX));
    const ry = Math.max(0, Math.min(rect.height - 1, rawY));
    const corner = 18;
    const edge = 8;
    const nearLeft = rx < corner;
    const nearRight = rx >= rect.width - corner;
    const nearTop = ry < corner;
    const nearBottom = ry >= rect.height - corner;
    if ((nearLeft || nearRight) && (nearTop || nearBottom))
        return {kind: 'resize', horizontal: nearLeft ? -1 : 1, vertical: nearTop ? -1 : 1};
    const horizontal = rx < edge ? -1 : rx >= rect.width - edge ? 1 : 0;
    const vertical = ry < edge ? -1 : ry >= rect.height - edge ? 1 : 0;
    if (horizontal || vertical)
        return {kind: 'resize', horizontal, vertical};
    if (rawX >= 0 && rawY >= 0 && rawX < rect.width && rawY < rect.height && ry < 48)
        return {kind: 'move'};
    return null;
}

export function resizedRect(rect, horizontal, vertical, dx, dy) {
    // Keep the opposite edge fixed when shrinking from the left or top.
    const minWidth = 64;
    const minHeight = 48;
    let {x, y, width, height} = rect;
    if (horizontal < 0) {
        width = Math.max(Math.min(minWidth, rect.width), rect.width - dx);
        x = rect.x + rect.width - width;
    } else if (horizontal > 0) {
        width = Math.max(Math.min(minWidth, rect.width), rect.width + dx);
    }
    if (vertical < 0) {
        height = Math.max(Math.min(minHeight, rect.height), rect.height - dy);
        y = rect.y + rect.height - height;
    } else if (vertical > 0) {
        height = Math.max(Math.min(minHeight, rect.height), rect.height + dy);
    }
    return {x: Math.round(x), y: Math.round(y),
        width: Math.round(width), height: Math.round(height)};
}

// Keep the pointer at the same offset inside a translated window.
export function translatedPointer(rect, offset, dx, dy) {
    return {x: Math.round(rect.x + dx + offset.x),
        y: Math.round(rect.y + dy + offset.y)};
}

export function swipeDirection(dx, dy, threshold) {
    if (Math.hypot(dx, dy) < threshold)
        return null;
    return Math.abs(dx) > Math.abs(dy)
        ? (dx < 0 ? 'left' : 'right')
        : (dy < 0 ? 'up' : 'down');
}

