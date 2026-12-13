import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme/Theme.js" as T

RowLayout {
    id: root
    property color color: "#ffffff"
    property string label: ""
    signal picked(color color)

    spacing: 10

    Text {
        text: root.label
        color: T.textSoft
        font.family: T.fontFamily
        font.pixelSize: 13
        Layout.fillWidth: true
    }

    Button {
        id: swatch
        implicitWidth: 74
        implicitHeight: 30
        activeFocusOnTab: true
        Accessible.name: root.label
        Accessible.description: qsTr("Elegir color")
        onClicked: dialog.open()

        background: Rectangle {
            radius: T.radiusSmall
            color: root.color
            border.width: swatch.activeFocus ? 2 : 1
            border.color: swatch.activeFocus ? T.accentHot : T.withAlpha("#000000", 0.35)
            Rectangle {
                anchors.fill: parent
                anchors.margins: 1
                radius: T.radiusSmall - 1
                color: "transparent"
                border.width: swatch.hovered ? 2 : 0
                border.color: "#ffffff"
            }
        }
        contentItem: Text {
            text: T.rgbString(root.color)
            color: "#ffffff"
            style: Text.Outline
            styleColor: "#000000"
            font.family: T.fontFamily
            font.pixelSize: 10
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    ColorDialog {
        id: dialog
        title: root.label
        selectedColor: root.color
        onAccepted: root.picked(selectedColor)
    }
}
