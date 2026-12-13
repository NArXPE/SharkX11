import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

    function stageSummary() {
        var stages = T.value(backend.draft, "dpi.stages", [])
        var active = T.value(backend.draft, "dpi.active", 2)
        return stages.length >= active ? stages[active - 1].dpi + " DPI" : "—"
    }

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
            spacing: 18

            PageHeader {
                title: qsTr("Resumen")
                subtitle: qsTr("Estado del X11 y accesos rápidos. Los cambios se escriben por sección y se comprueban leyendo de nuevo.")
                applyText: qsTr("Aplicar todo")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.applyAllNow(false)
            }

            // hero ------------------------------------------------------------
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 260
                radius: T.radius
                color: T.surface
                border.width: 1
                border.color: T.border

                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 24
                    spacing: 24

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Text {
                            text: qsTr("Tu X11, a tu manera.")
                            color: T.text
                            font.family: T.fontFamily
                            font.pixelSize: 34
                            font.weight: Font.Black
                        }
                        Text {
                            text: qsTr("DPI, iluminación, polling, botones y macros directos por hidraw. Sin Wine, sin nube y con copia de seguridad antes de escribir.")
                            color: T.muted
                            font.family: T.fontFamily
                            font.pixelSize: 14
                            lineHeight: 1.35
                            wrapMode: Text.WordWrap
                            Layout.fillWidth: true
                            Layout.maximumWidth: 560
                        }
                        RowLayout {
                            spacing: 10
                            Rectangle {
                                radius: 999
                                color: T.accentSoft
                                border.width: 1
                                border.color: T.withAlpha(T.accent, 0.45)
                                implicitHeight: 30
                                implicitWidth: pollLabel.implicitWidth + 24
                                Text {
                                    id: pollLabel
                                    anchors.centerIn: parent
                                    text: T.value(backend.draft, "polling", 1000) + " Hz"
                                    color: T.accentHot
                                    font.family: T.fontFamily
                                    font.pixelSize: 12
                                    font.weight: Font.DemiBold
                                }
                            }
                            StatusPill {
                                text: backend.asleep ? qsTr("Ratón dormido") : (backend.ready ? qsTr("Dispositivo listo") : qsTr("Esperando dispositivo"))
                                tone: backend.asleep ? "warning" : (backend.ready ? "success" : "warning")
                            }
                        }
                        Item { Layout.fillHeight: true }
                        RowLayout {
                            spacing: 10
                            AccentButton {
                                text: qsTr("Abrir diagnóstico")
                                compact: true
                                onClicked: {
                                    backend.gotoPage(8)
                                    backend.runDiagnostics()
                                }
                            }
                            AccentButton {
                                text: qsTr("Perfiles")
                                compact: true
                                onClicked: backend.gotoPage(7)
                            }
                        }
                    }

                    Item {
                        Layout.preferredWidth: 240
                        Layout.fillHeight: true
                        Image {
                            anchors.centerIn: parent
                            source: backend.asset("mouse.svg")
                            sourceSize.width: 220
                            sourceSize.height: 300
                            fillMode: Image.PreserveAspectFit
                            Accessible.name: qsTr("Ilustración del ratón Attack Shark X11")
                        }
                        Rectangle {
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 8
                            width: 170
                            height: 16
                            radius: 8
                            color: T.withAlpha(T.accent, 0.22)
                        }
                    }
                }
            }

            // quick cards ----------------------------------------------------
            GridLayout {
                Layout.fillWidth: true
                columns: 3
                columnSpacing: 16
                rowSpacing: 16

                Card {
                    title: backend.ready ? qsTr("DPI activo") : qsTr("DPI seleccionado")
                    Text {
                        text: page.stageSummary()
                        color: T.text
                        font.family: T.fontFamily
                        font.pixelSize: 28
                        font.weight: Font.Bold
                    }
                    Text {
                        text: qsTr("Etapa %1 de 6 · %2").arg(T.value(backend.draft, "dpi.active", 2)).arg(T.value(backend.draft, "dpi.angle_snap", false) ? qsTr("angle snap on") : qsTr("angle snap off"))
                        color: T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 12
                    }
                    AccentButton {
                        text: qsTr("Editar DPI")
                        compact: true
                        onClicked: backend.gotoPage(1)
                    }
                }

                Card {
                    title: qsTr("Iluminación")
                    Text {
                        text: qsTr("Modo: %1").arg(T.value(backend.draft, "lighting.mode", "off"))
                        color: T.text
                        font.family: T.fontFamily
                        font.pixelSize: 18
                        font.weight: Font.DemiBold
                    }
                    RowLayout {
                        spacing: 8
                        Rectangle {
                            width: 18
                            height: 18
                            radius: 4
                            color: T.hexFromArray(T.value(backend.draft, "lighting.color", [0, 255, 0]))
                        }
                        Text {
                            text: qsTr("Brillo %1 · Velocidad %2").arg(T.value(backend.draft, "lighting.brightness", 8)).arg(T.value(backend.draft, "lighting.speed", 6))
                            color: T.muted
                            font.family: T.fontFamily
                            font.pixelSize: 12
                        }
                    }
                    AccentButton {
                        text: qsTr("Editar luces")
                        compact: true
                        onClicked: backend.gotoPage(2)
                    }
                }

                Card {
                    title: qsTr("Batería")
                    Text {
                        text: backend.battery >= 0 ? backend.battery + " %" : "—"
                        color: backend.battery >= 0 && backend.battery <= 20 ? T.danger : T.text
                        font.family: T.fontFamily
                        font.pixelSize: 28
                        font.weight: Font.Bold
                    }
                    Text {
                        text: backend.charging ? qsTr("Cargando por cable") : (backend.battery >= 0 ? qsTr("Sin cargar") : qsTr("Sin datos"))
                        color: backend.charging ? T.info : T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 12
                    }
                    AccentButton {
                        text: qsTr("Energía")
                        compact: true
                        onClicked: backend.gotoPage(6)
                    }
                }
            }

            Card {
                title: qsTr("Avisos de seguridad")
                StatusPill {
                    text: qsTr("Solo se escriben 0x04, 0x05, 0x06, 0x08 y 0x09. 0x0B es de solo lectura.")
                    tone: "info"
                }
                StatusPill {
                    text: qsTr("Cada escritura espera ACK y se verifica por lectura cuando el firmware lo permite.")
                    tone: "success"
                }
                StatusPill {
                    text: qsTr("Botones y macros no se pueden leer del ratón: el JSON local es la fuente de verdad.")
                    tone: "warning"
                }
            }
        }
    }
}
