import QtQuick
import QtQuick.Layouts
import "../theme/Theme.js" as T

RowLayout {
    id: root
    property string text: ""
    property string tone: "neutral" // neutral | success | warning | error | info
    spacing: 8

    Rectangle {
        width: 8
        height: 8
        radius: 4
        color: root.tone === "success" ? T.success
             : root.tone === "warning" ? T.warning
             : root.tone === "error" ? T.danger
             : root.tone === "info" ? T.info
             : T.muted
    }
    Text {
        text: root.text
        color: root.tone === "error" ? T.danger : (root.tone === "neutral" ? T.muted : T.textSoft)
        font.family: T.fontFamily
        font.pixelSize: 12
    }
}
