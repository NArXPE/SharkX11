import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme/Theme.js" as T

AbstractButton {
    id: root
    property string glyph: ""
    property string label: ""
    property string badge: ""
    checkable: true
    activeFocusOnTab: true
    implicitHeight: 44
    Layout.fillWidth: true
    Accessible.name: label
    Accessible.role: Accessible.PageTab

    background: Rectangle {
        radius: T.radiusSmall
        color: root.checked ? T.accentSoft : (root.hovered ? T.surfaceAlt : "transparent")
        border.width: root.activeFocus ? 2 : (root.checked ? 1 : 0)
        border.color: root.activeFocus ? T.accentHot : T.withAlpha(T.accent, 0.55)
        Behavior on color { ColorAnimation { duration: 120 } }
        Rectangle {
            visible: root.checked
            width: 3
            height: 20
            radius: 2
            color: T.accent
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            anchors.leftMargin: 1
        }
    }

    contentItem: RowLayout {
        spacing: 12
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 16
        anchors.rightMargin: 12
        Text {
            text: root.glyph
            color: root.checked ? T.accentHot : T.muted
            font.family: T.fontFamily
            font.pixelSize: 16
            width: 20
            horizontalAlignment: Text.AlignHCenter
        }
        Text {
            text: root.label
            color: root.checked ? T.text : T.textSoft
            font.family: T.fontFamily
            font.pixelSize: 14
            font.weight: root.checked ? Font.DemiBold : Font.Normal
            Layout.fillWidth: true
        }
        Text {
            text: root.badge
            visible: root.badge !== ""
            color: T.muted
            font.family: T.fontFamily
            font.pixelSize: 11
        }
    }

    Keys.onSpacePressed: clicked()
    Keys.onReturnPressed: clicked()
}
