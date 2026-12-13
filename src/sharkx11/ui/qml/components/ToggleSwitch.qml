import QtQuick
import QtQuick.Controls
import "../theme/Theme.js" as T

Switch {
    id: root
    activeFocusOnTab: true
    implicitHeight: 28
    implicitWidth: 48
    Accessible.name: text !== "" ? text : "toggle"

    indicator: Rectangle {
        implicitWidth: 42
        implicitHeight: 24
        x: root.leftPadding
        y: (root.height - height) / 2
        radius: 12
        color: root.checked ? T.accent : T.surfaceHigh
        border.width: root.activeFocus ? 2 : 1
        border.color: root.activeFocus ? T.accentHot : (root.checked ? T.accent : T.border)
        Rectangle {
            x: root.checked ? parent.width - width - 3 : 3
            y: 3
            width: 18
            height: 18
            radius: 9
            color: root.checked ? "#ffffff" : T.muted
            Behavior on x { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }
        }
        Behavior on color { ColorAnimation { duration: 140 } }
    }

    contentItem: Item { }
}
