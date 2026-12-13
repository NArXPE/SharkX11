import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

    property var rates: [
        { hz: 125, title: qsTr("Ahorro de energía"), hint: qsTr("Máximo en cable. Ideal para batería.") },
        { hz: 250, title: qsTr("Oficina"), hint: qsTr("Equilibrio entre latencia y consumo.") },
        { hz: 500, title: qsTr("Gaming"), hint: qsTr("Respuesta rápida para uso general.") },
        { hz: 1000, title: qsTr("E-sports"), hint: qsTr("Máxima frecuencia por 2.4G.") }
    ]

    Flickable {
        anchors.fill: parent
        clip: true
        contentWidth: width
        contentHeight: content.implicitHeight + 2 * T.pagePadding
        boundsBehavior: Flickable.StopAtBounds

        ColumnLayout {
            id: content
            x: T.pagePadding
            y: T.pagePadding
            width: parent.width - 2 * T.pagePadding
            spacing: 16

            PageHeader {
                title: qsTr("Polling")
                subtitle: qsTr("Frecuencia de sondeo del ratón. Se escribe en el informe 0x06 y el checksum es el complemento del byte de tasa.")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.applySectionNow("polling")
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 16
                rowSpacing: 16

                Repeater {
                    model: page.rates
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 132
                        radius: T.radius
                        color: T.value(backend.draft, "polling", 1000) === modelData.hz ? T.accentSoft : T.surface
                        border.width: activeFocus ? 2 : 1
                        border.color: activeFocus ? T.accentHot : (T.value(backend.draft, "polling", 1000) === modelData.hz ? T.withAlpha(T.accent, 0.6) : T.border)
                        activeFocusOnTab: true
                        Accessible.name: modelData.hz + " Hz, " + modelData.title
                        Accessible.role: Accessible.RadioButton
                        Accessible.checked: T.value(backend.draft, "polling", 1000) === modelData.hz
                        Keys.onSpacePressed: backend.edit("polling", modelData.hz)
                        Keys.onReturnPressed: backend.edit("polling", modelData.hz)

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: backend.edit("polling", modelData.hz)
                        }

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 20
                            spacing: 18
                            Text {
                                text: modelData.hz
                                color: T.value(backend.draft, "polling", 1000) === modelData.hz ? T.accentHot : T.text
                                font.family: T.fontFamily
                                font.pixelSize: 38
                                font.weight: Font.Black
                            }
                            ColumnLayout {
                                spacing: 4
                                Text {
                                    text: modelData.title
                                    color: T.text
                                    font.family: T.fontFamily
                                    font.pixelSize: 16
                                    font.weight: Font.DemiBold
                                }
                                Text {
                                    text: modelData.hint
                                    color: T.muted
                                    font.family: T.fontFamily
                                    font.pixelSize: 12
                                    wrapMode: Text.WordWrap
                                    Layout.fillWidth: true
                                }
                                Text {
                                    visible: modelData.hz > 125 && backend.info && backend.info.transport === "USB"
                                    text: qsTr("En cable el firmware limita el polling a 125 Hz.")
                                    color: T.warning
                                    font.family: T.fontFamily
                                    font.pixelSize: 11
                                    wrapMode: Text.WordWrap
                                    Layout.fillWidth: true
                                }
                            }
                            Item { Layout.fillWidth: true }
                            Rectangle {
                                width: 20
                                height: 20
                                radius: 10
                                color: "transparent"
                                border.width: 2
                                border.color: T.value(backend.draft, "polling", 1000) === modelData.hz ? T.accent : T.border
                                Rectangle {
                                    anchors.centerIn: parent
                                    width: 10
                                    height: 10
                                    radius: 5
                                    visible: T.value(backend.draft, "polling", 1000) === modelData.hz
                                    color: T.accent
                                }
                            }
                        }
                    }
                }
            }

            Card {
                title: qsTr("Persistencia")
                Text {
                    text: qsTr("El X11 guarda el polling en su memoria y lo conserva tras apagarlo. SharkX11 vuelve a leer el informe para confirmarlo antes de dar el cambio por bueno.")
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
        }
    }
}
