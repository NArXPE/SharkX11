import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme/Theme.js" as T

Rectangle {
    id: root
    property string title: ""
    property string subtitle: ""
    default property alias contentData: body.data
    Layout.fillWidth: true
    implicitHeight: layout.implicitHeight + 40
    color: T.surface
    radius: T.radius
    border.width: 1
    border.color: T.border

    ColumnLayout {
        id: layout
        x: 20
        y: 20
        width: root.width - 40
        spacing: 14

        ColumnLayout {
            visible: root.title !== "" || root.subtitle !== ""
            Layout.fillWidth: true
            spacing: 4
            Text {
                text: root.title
                visible: root.title !== ""
                color: T.text
                font.family: T.fontFamily
                font.pixelSize: 17
                font.weight: Font.DemiBold
                Accessible.role: Accessible.Heading
                Accessible.name: root.title
            }
            Text {
                text: root.subtitle
                visible: root.subtitle !== ""
                color: T.muted
                font.family: T.fontFamily
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
        }

        ColumnLayout {
            id: body
            Layout.fillWidth: true
            spacing: 12
        }
    }
}
