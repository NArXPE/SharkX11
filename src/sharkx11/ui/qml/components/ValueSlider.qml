import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme/Theme.js" as T

ColumnLayout {
    id: root
    property string label: ""
    property string hint: ""
    property int value: 0
    property int from: 0
    property int to: 100
    property int stepSize: 1
    property string suffix: ""
    property bool enabledControl: true
    signal moved(int value)

    spacing: 6

    RowLayout {
        Layout.fillWidth: true
        Text {
            text: root.label
            color: T.textSoft
            font.family: T.fontFamily
            font.pixelSize: 13
            Layout.fillWidth: true
        }
        Text {
            text: root.value + root.suffix
            color: T.text
            font.family: T.fontFamily
            font.pixelSize: 13
            font.weight: Font.DemiBold
            font.features: { "tnum": 1 }
        }
    }

    Slider {
        id: slider
        Layout.fillWidth: true
        from: root.from
        to: root.to
        stepSize: root.stepSize
        value: root.value
        enabled: root.enabledControl
        activeFocusOnTab: true
        Accessible.name: root.label
        onMoved: {
            var v = Math.round(slider.value / root.stepSize) * root.stepSize
            root.moved(v)
        }

        background: Rectangle {
            x: slider.leftPadding
            y: slider.topPadding + slider.availableHeight / 2 - height / 2
            implicitWidth: 200
            implicitHeight: 4
            width: slider.availableWidth
            height: implicitHeight
            radius: 2
            color: T.surfaceHigh
            Rectangle {
                width: slider.visualPosition * parent.width
                height: parent.height
                radius: 2
                color: T.accent
            }
        }

        handle: Rectangle {
            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
            y: slider.topPadding + slider.availableHeight / 2 - height / 2
            width: 16
            height: 16
            radius: 8
            color: slider.pressed || slider.hovered ? T.accentHot : T.text
            border.width: 2
            border.color: slider.activeFocus ? T.accentHot : T.bg
        }
    }

    Text {
        visible: root.hint !== ""
        text: root.hint
        color: T.muted
        font.family: T.fontFamily
        font.pixelSize: 11
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
}
