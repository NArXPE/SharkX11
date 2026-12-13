import QtQuick
import QtQuick.Controls
import "../theme/Theme.js" as T

Button {
    id: root
    property bool primary: false
    property bool danger: false
    property bool compact: false
    implicitHeight: compact ? 32 : 38
    implicitWidth: Math.max(compact ? 88 : 110, label.implicitWidth + (compact ? 24 : 34))
    activeFocusOnTab: true
    opacity: enabled ? 1.0 : 0.38
    Accessible.name: text

    contentItem: Text {
        id: label
        text: root.text
        color: !root.enabled ? T.muted
             : root.primary ? "#ffffff" : (root.danger ? T.danger : T.textSoft)
        font.family: T.fontFamily
        font.pixelSize: root.compact ? 12 : 13
        font.weight: Font.DemiBold
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }

    background: Rectangle {
        radius: T.radiusSmall
        color: !root.enabled ? T.surfaceAlt
             : root.primary
               ? (root.hovered ? T.accentHot : T.accent)
               : (root.danger ? T.withAlpha(T.danger, root.hovered ? 0.18 : 0.08)
                              : (root.hovered ? T.surfaceHigh : T.surfaceAlt))
        border.width: root.activeFocus ? 1 : (root.primary ? 0 : 1)
        border.color: root.activeFocus ? T.accentHot
                    : root.danger ? T.withAlpha(T.danger, 0.4) : T.border
        Behavior on color { ColorAnimation { duration: 120 } }
    }
}
