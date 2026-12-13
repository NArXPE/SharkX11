import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

    function frameKeys() {
        return backend.diagnostics && backend.diagnostics.frames ? Object.keys(backend.diagnostics.frames) : []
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
            spacing: 16

            PageHeader {
                title: qsTr("Ajustes y diagnóstico")
                subtitle: qsTr("Idioma, autostart, lecturas crudas y estado de los informes. El diagnóstico no escribe nada.")
                applyText: qsTr("Leer diagnóstico")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.runDiagnostics()
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 16

                Card {
                    Layout.fillWidth: true
                    title: qsTr("Aplicación")
                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: qsTr("Idioma")
                            color: T.textSoft
                            font.family: T.fontFamily
                            font.pixelSize: 13
                            Layout.fillWidth: true
                        }
                        ComboBox {
                            id: languageBox
                            Layout.preferredWidth: 160
                            model: [{ key: "es", label: "Español" }, { key: "en", label: "English" }]
                            textRole: "label"
                            currentIndex: backend.language === "en" ? 1 : 0
                            Accessible.name: qsTr("Idioma")
                            onActivated: function (index) { backend.setLanguage(model[index].key) }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: qsTr("Iniciar minimizado en la bandeja")
                                color: T.textSoft
                                font.family: T.fontFamily
                                font.pixelSize: 13
                            }
                            Text {
                                text: qsTr("Crea ~/.config/autostart/io.github.carlos.SharkX11.desktop")
                                color: T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 10
                            }
                        }
                        ToggleSwitch {
                            checked: backend.autostart
                            onToggled: backend.setAutostart(checked)
                            Accessible.name: qsTr("Iniciar minimizado en la bandeja")
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: qsTr("Cerrar la ventana la oculta en la bandeja")
                                color: T.textSoft
                                font.family: T.fontFamily
                                font.pixelSize: 13
                            }
                            Text {
                                text: qsTr("Usa «Salir» aquí o en el menú de la bandeja para terminar la app.")
                                color: T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 10
                            }
                        }
                        AccentButton {
                            text: qsTr("Salir")
                            danger: true
                            compact: true
                            onClicked: backend.quit()
                        }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    title: qsTr("Acerca de")
                    Text {
                        text: "SharkX11 " + backend.version
                        color: T.text
                        font.family: T.fontFamily
                        font.pixelSize: 18
                        font.weight: Font.Bold
                    }
                    Text {
                        text: qsTr("Configurador libre (MIT) para Attack Shark X11. No afiliado a Attack Shark.")
                        color: T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                    Text {
                        text: "<a href='https://github.com/NArXPE/SharkX11'>github.com/carlos/SharkX11</a>"
                        textFormat: Text.RichText
                        color: T.textSoft
                        linkColor: T.accentHot
                        font.family: T.fontFamily
                        font.pixelSize: 12
                        onLinkActivated: function (link) { Qt.openUrlExternally(link) }
                    }
                }
            }

            Card {
                title: qsTr("Diagnóstico de informes")
                RowLayout {
                    Layout.fillWidth: true
                    StatusPill {
                        text: backend.diagnostics && backend.diagnostics.version
                              ? qsTr("Firmware %1 · %2").arg(backend.diagnostics.version).arg(backend.diagnostics.transport)
                              : qsTr("Pulsa «Leer diagnóstico»")
                        tone: backend.diagnostics && backend.diagnostics.version ? "success" : "neutral"
                    }
                    Item { Layout.fillWidth: true }
                    AccentButton {
                        text: qsTr("Ejecutar")
                        compact: true
                        enabled: backend.ready && !backend.busy
                        onClicked: backend.runDiagnostics()
                    }
                }

                Repeater {
                    model: page.frameKeys()
                    delegate: RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        Text {
                            text: modelData
                            color: T.accentHot
                            font.family: "JetBrains Mono"
                            font.pixelSize: 11
                            Layout.preferredWidth: 46
                        }
                        Text {
                            text: backend.diagnostics.frames[modelData]
                            color: T.textSoft
                            font.family: "JetBrains Mono"
                            font.pixelSize: 11
                            wrapMode: Text.WrapAnywhere
                            Layout.fillWidth: true
                        }
                    }
                }

                Repeater {
                    model: backend.diagnostics && backend.diagnostics.checks ? Object.keys(backend.diagnostics.checks) : []
                    delegate: RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        StatusPill {
                            text: modelData
                            tone: backend.diagnostics.checks[modelData].ok ? "success" : "error"
                        }
                        Text {
                            text: backend.diagnostics.checks[modelData].ok
                                  ? JSON.stringify(backend.diagnostics.checks[modelData])
                                  : backend.diagnostics.checks[modelData].error
                            color: T.muted
                            font.family: "JetBrains Mono"
                            font.pixelSize: 10
                            wrapMode: Text.WrapAnywhere
                            Layout.fillWidth: true
                        }
                    }
                }
            }

            Card {
                title: qsTr("Lista negra y límites")
                StatusPill { text: qsTr("0x0B solo lectura: escribir puede desemparejar el receptor 2.4G."); tone: "error" }
                StatusPill { text: qsTr("Bloqueados 0x10 (bootloader), 0x07, 0x0A, 0x0C y el preámbulo 0c 0a 01 fe 01 fe."); tone: "warning" }
                StatusPill { text: qsTr("No se escribe ningún informe si el modelo de 0x03 byte 1 no es 0x55."); tone: "info" }
                StatusPill { text: qsTr("Mínimo 1 s entre escrituras; si el ratón duerme, se pide moverlo y no se reanuda a ciegas."); tone: "success" }
                Text {
                    text: qsTr("Guía completa en docs/PROTOCOL.md. El informe de ingeniería inversa está en docs/research/Informe_X11_MS4.md.")
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
        }
    }
}
