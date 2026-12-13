import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme/Theme.js" as T

ColumnLayout {
    id: root
    property string title: ""
    property string body: ""
    property string actionText: ""
    signal action()
    spacing: 12

    Text {
        text: root.title
        color: T.text
        font.family: T.fontFamily
        font.pixelSize: 18
        font.weight: Font.DemiBold
    }
    Text {
        text: root.body
        color: T.muted
        font.family: T.fontFamily
        font.pixelSize: 13
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
    AccentButton {
        visible: root.actionText !== ""
        text: root.actionText
        compact: true
        onClicked: root.action()
    }
}
