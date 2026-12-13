import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme/Theme.js" as T

RowLayout {
    id: root
    property string title: ""
    property string subtitle: ""
    property bool applyEnabled: true
    property bool applying: false
    property string applyText: qsTr("Aplicar")
    signal apply()

    Layout.fillWidth: true
    spacing: 18

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 4
        Text {
            text: root.title
            color: T.text
            font.family: T.fontFamily
            font.pixelSize: 26
            font.weight: Font.Bold
            Accessible.role: Accessible.Heading
            Accessible.name: root.title
        }
        Text {
            text: root.subtitle
            color: T.muted
            font.family: T.fontFamily
            font.pixelSize: 13
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
    }

    AccentButton {
        text: (root.applying && root.applyEnabled) ? qsTr("Trabajando…") : root.applyText
        primary: true
        enabled: root.applyEnabled && !root.applying
        onClicked: root.apply()
        Accessible.description: qsTr("Escribe esta sección en el ratón y verifica la lectura")
    }
}
