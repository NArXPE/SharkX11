.pragma library

// SharkX11 visual tokens: dark gaming surface, one red accent, no gradients
// except the mouse artwork.
var bg = "#0b0d10"
var sidebar = "#0f1216"
var surface = "#14181e"
var surfaceAlt = "#1a1f26"
var surfaceHigh = "#20262f"
var border = "#29303a"
var borderSoft = "#1f252d"
var text = "#eef1f6"
var textSoft = "#c6ccd5"
var muted = "#8b95a3"
var accent = "#e2211c"
var accentHot = "#ff3b34"
var accentSoft = "#3a1512"
var success = "#3ddc84"
var warning = "#ffb020"
var danger = "#ff5c5c"
var info = "#5aa9ff"

var fontFamily = "Inter"
var fontFallback = "Noto Sans"
var radius = 12
var radiusSmall = 8
var pagePadding = 28
var navWidth = 236

function withAlpha(hex, alpha) {
    var h = hex.replace("#", "")
    if (h.length === 8) h = h.substring(0, 6)
    var a = Math.round(Math.max(0, Math.min(1, alpha)) * 255).toString(16)
    if (a.length === 1) a = "0" + a
    return "#" + a + h
}

function rgbString(color) {
    var r = Math.round(color.r * 255)
    var g = Math.round(color.g * 255)
    var b = Math.round(color.b * 255)
    return "#" + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1)
}

function hexToColor(hex) {
    return Qt.color(hex)
}

function hexFromArray(array) {
    if (!array || array.length < 3) return "#ffffff"
    var h = function (n) { var s = Math.round(n).toString(16); return s.length === 1 ? "0" + s : s }
    return "#" + h(array[0]) + h(array[1]) + h(array[2])
}

function arrayFromHex(hex) {
    var h = hex.replace("#", "")
    return [parseInt(h.substring(0, 2), 16), parseInt(h.substring(2, 4), 16), parseInt(h.substring(4, 6), 16)]
}

function clone(value) {
    return JSON.parse(JSON.stringify(value))
}

function value(root, path, fallback) {
    var node = root
    if (!node) return fallback
    var parts = String(path).split(".")
    for (var i = 0; i < parts.length; i++) {
        if (node === undefined || node === null) return fallback
        node = node[parts[i]]
    }
    return node === undefined || node === null ? fallback : node
}
