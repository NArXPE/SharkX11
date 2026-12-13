import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

    function activeName() {
        for (var i = 0; i < backend.profiles.length; i++)
            if (backend.profiles[i].active) return backend.profiles[i].name
        return "—"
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
                title: qsTr("Perfiles")
                subtitle: qsTr("Los perfiles viven en el PC como JSON versionado. Aplicar un perfil escribe solo las secciones que difieren, salvo que fuerces la reescritura completa.")
                applyText: qsTr("Aplicar todo")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.applyAllNow(false)
            }

            Card {
                title: qsTr("Perfil activo")
                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        text: page.activeName()
                        color: T.text
                        font.family: T.fontFamily
                        font.pixelSize: 24
                        font.weight: Font.Bold
                        Layout.fillWidth: true
                    }
                    AccentButton {
                        text: qsTr("Aplicar todo ahora")
                        primary: true
                        enabled: backend.ready && !backend.busy
                        onClicked: backend.applyAllNow(true)
                    }
                }
            }

            Card {
                title: qsTr("Guardar el estado actual")
                RowLayout {
                    Layout.fillWidth: true
                    TextField {
                        id: profileName
                        Layout.fillWidth: true
                        placeholderText: qsTr("Nombre del perfil")
                        maximumLength: 30
                        font.family: T.fontFamily
                        Accessible.name: qsTr("Nombre del perfil")
                    }
                    AccentButton {
                        text: qsTr("Guardar")
                        primary: true
                        enabled: profileName.text.trim() !== ""
                        onClicked: {
                            backend.saveProfile(profileName.text.trim(), JSON.stringify(backend.draft))
                            profileName.text = ""
                        }
                    }
                    AccentButton {
                        text: qsTr("Importar…")
                        onClicked: importDialog.open()
                    }
                }
                Text {
                    text: qsTr("Los perfiles se guardan en ~/.config/sharkx11/profiles (o su equivalente dentro del Flatpak).")
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }

            Repeater {
                model: backend.profiles
                delegate: Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 70
                    radius: T.radius
                    color: T.surface
                    border.width: 1
                    border.color: T.border

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 12
                        Rectangle {
                            width: 8
                            height: 32
                            radius: 4
                            color: modelData.active ? T.accent : T.border
                        }
                        Text {
                            text: modelData.name
                            color: T.text
                            font.family: T.fontFamily
                            font.pixelSize: 15
                            font.weight: modelData.active ? Font.DemiBold : Font.Normal
                            Layout.fillWidth: true
                        }
                        StatusPill {
                            visible: modelData.active
                            text: qsTr("Activo")
                            tone: "success"
                        }
                        AccentButton {
                            text: qsTr("Aplicar")
                            compact: true
                            primary: true
                            enabled: backend.ready && !backend.busy
                            onClicked: backend.applyProfile(modelData.name)
                        }
                        AccentButton {
                            text: qsTr("Exportar")
                            compact: true
                            onClicked: backend.exportProfile(modelData.name)
                        }
                        AccentButton {
                            text: qsTr("Eliminar")
                            compact: true
                            danger: true
                            onClicked: backend.deleteProfile(modelData.name)
                        }
                    }
                }
            }

            Card {
                visible: backend.profiles.length === 0
                title: qsTr("Sin perfiles todavía")
                Text {
                    text: qsTr("Guarda el estado actual con un nombre para tener un punto de partida. Después podrás aplicar solo las diferencias o forzar una reescritura completa.")
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }

            Card {
                title: qsTr("Copias de seguridad")
                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        text: qsTr("Se crea una copia antes de la primera escritura y otra antes de cada reset o restauración.")
                        color: T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                    AccentButton {
                        text: qsTr("Crear copia ahora")
                        compact: true
                        enabled: backend.ready && !backend.busy
                        onClicked: backend.createBackup()
                    }
                }

                Repeater {
                    model: backend.backups
                    delegate: RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Text {
                            text: modelData.created + " · " + modelData.kind
                            color: T.textSoft
                            font.family: T.fontFamily
                            font.pixelSize: 12
                            Layout.fillWidth: true
                        }
                        Text {
                            text: modelData.note
                            color: T.muted
                            font.family: T.fontFamily
                            font.pixelSize: 10
                            elide: Text.ElideRight
                            Layout.maximumWidth: 220
                        }
                        AccentButton {
                            text: qsTr("Restaurar")
                            compact: true
                            enabled: backend.ready && !backend.busy
                            onClicked: backend.restoreBackup(modelData.path)
                        }
                    }
                }
            }

            Card {
                title: qsTr("Reset")
                Text {
                    text: qsTr("Restablecer escribe el ratón. SharkX11 guarda una copia previa y te pide confirmación. «Inicial» vuelve al primer snapshot de esta unidad; «Fábrica» usa los valores documentados.")
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
                RowLayout {
                    spacing: 10
                    AccentButton {
                        text: qsTr("Volver al estado inicial")
                        compact: true
                        enabled: backend.ready && !backend.busy
                        onClicked: resetDialog.open()
                    }
                    AccentButton {
                        text: qsTr("Valores de fábrica")
                        compact: true
                        danger: true
                        enabled: backend.ready && !backend.busy
                        onClicked: factoryDialog.open()
                    }
                }
            }
        }
    }

    FileDialog {
        id: importDialog
        title: qsTr("Importar perfil")
        nameFilters: [qsTr("Perfiles SharkX11 (*.json)"), qsTr("Todos los archivos (*)")]
        onAccepted: backend.importProfile(selectedFile)
    }

    Dialog {
        id: resetDialog
        title: qsTr("Volver al estado inicial")
        modal: true
        anchors.centerIn: parent
        width: 460
        standardButtons: Dialog.Cancel
        Text {
            width: parent.width
            wrapMode: Text.WordWrap
            color: T.textSoft
            font.family: T.fontFamily
            text: qsTr("Se guardará una copia del estado actual y se aplicará el primer snapshot de esta unidad.")
        }
        footer: RowLayout {
            AccentButton { text: qsTr("Cancelar"); compact: true; onClicked: resetDialog.close() }
            Item { Layout.fillWidth: true }
            AccentButton { text: qsTr("Restaurar inicial"); primary: true; compact: true; onClicked: { backend.reset("initial"); resetDialog.close() } }
        }
    }

    Dialog {
        id: factoryDialog
        title: qsTr("Valores de fábrica")
        modal: true
        anchors.centerIn: parent
        width: 460
        standardButtons: Dialog.Cancel
        Text {
            width: parent.width
            wrapMode: Text.WordWrap
            color: T.textSoft
            font.family: T.fontFamily
            text: qsTr("Se guardará una copia y se aplicarán los valores documentados: 800/1600/2400/3200/5000/22000 DPI, etapa 2, 1000 Hz, luces apagadas, debounce 4.")
        }
        footer: RowLayout {
            AccentButton { text: qsTr("Cancelar"); compact: true; onClicked: factoryDialog.close() }
            Item { Layout.fillWidth: true }
            AccentButton { text: qsTr("Aplicar fábrica"); primary: true; compact: true; onClicked: { backend.reset("factory"); factoryDialog.close() } }
        }
    }
}
