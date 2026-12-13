import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page
    property int rev: 0
    property int slotDraft: 1

    Connections {
        target: backend
        function onMacroChanged() { page.rev++ }
        function onSettingsChanged() { page.rev++ }
    }

    function macroList() {
        var _ = page.rev
        var macros = T.value(backend.draft, "macros", {})
        var list = []
        for (var key in macros) {
            var macro = macros[key]
            list.push({
                slot: parseInt(key, 10),
                name: macro.name || ("Macro " + key),
                count: (macro.events || []).length,
                mode: macro.mode || "repeat",
                loops: macro.loops || 1
            })
        }
        list.sort(function (a, b) { return a.slot - b.slot })
        return list
    }

    function modeLabel(mode) {
        if (mode === "until_press") return qsTr("Hasta pulsar una tecla")
        if (mode === "hold") return qsTr("Mientras se mantiene")
        return qsTr("Bucle fijo")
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
                title: qsTr("Macros")
                subtitle: qsTr("Graba teclas y botones, guárdalo onboard y asígnalo a un botón. El X11 no devuelve la macro; se confirma con ACK.")
                applyEnabled: backend.ready && page.macroList().length > 0
                applying: backend.busy
                applyText: qsTr("Reescribir macros")
                onApply: backend.applyAllNow(true)
            }

            // recorder -----------------------------------------------------
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: recorder.implicitHeight + 36
                radius: T.radius
                color: backend.recording ? T.withAlpha(T.accent, 0.1) : T.surface
                border.width: 1
                border.color: backend.recording ? T.withAlpha(T.accent, 0.6) : T.border

                ColumnLayout {
                    id: recorder
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        Rectangle {
                            width: 12
                            height: 12
                            radius: 6
                            color: backend.recording ? T.accent : T.muted
                            SequentialAnimation on opacity {
                                running: backend.recording
                                loops: Animation.Infinite
                                NumberAnimation { to: 0.3; duration: 600 }
                                NumberAnimation { to: 1; duration: 600 }
                            }
                        }
                        Text {
                            text: backend.recording ? qsTr("Grabando…") : qsTr("Grabador de macros")
                            color: T.text
                            font.family: T.fontFamily
                            font.pixelSize: 16
                            font.weight: Font.DemiBold
                            Layout.fillWidth: true
                        }
                        Text {
                            text: qsTr("%1 eventos").arg(backend.recordedEvents)
                            color: T.muted
                            font.family: T.fontFamily
                            font.pixelSize: 12
                        }
                        AccentButton {
                            visible: !backend.recording
                            text: qsTr("Grabar")
                            primary: true
                            compact: true
                            enabled: backend.ready
                            onClicked: backend.recordStart()
                        }
                        AccentButton {
                            visible: backend.recording
                            text: qsTr("Detener")
                            danger: true
                            compact: true
                            onClicked: backend.recordStop()
                        }
                    }

                    Text {
                        text: qsTr("Se graban teclas y botones del ratón; el movimiento no existe en el protocolo. Al grabar se escuchan los dispositivos del X11 y el teclado documentado mientras la ventana está abierta.")
                        color: T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    GridLayout {
                        Layout.fillWidth: true
                        columns: 3
                        columnSpacing: 14
                        rowSpacing: 10

                        ColumnLayout {
                            spacing: 4
                            Text { text: qsTr("Nombre"); color: T.muted; font.family: T.fontFamily; font.pixelSize: 11 }
                            TextField {
                                id: nameField
                                Layout.preferredWidth: 220
                                placeholderText: qsTr("Macro nueva")
                                maximumLength: 20
                                font.family: T.fontFamily
                                Accessible.name: qsTr("Nombre de la macro")
                            }
                        }

                        ColumnLayout {
                            spacing: 4
                            Text { text: qsTr("Botón"); color: T.muted; font.family: T.fontFamily; font.pixelSize: 11 }
                            ComboBox {
                                id: buttonField
                                Layout.preferredWidth: 170
                                model: [
                                    { key: "forward", label: qsTr("Adelante") },
                                    { key: "back", label: qsTr("Atrás") },
                                    { key: "middle", label: qsTr("Rueda") },
                                    { key: "right", label: qsTr("Derecho") }
                                ]
                                textRole: "label"
                                Accessible.name: qsTr("Botón")
                            }
                        }

                        ColumnLayout {
                            spacing: 4
                            Text { text: qsTr("Ranura"); color: T.muted; font.family: T.fontFamily; font.pixelSize: 11 }
                            SpinBox {
                                id: slotField
                                from: 1
                                to: 18
                                value: 1
                                Accessible.name: qsTr("Ranura de macro")
                            }
                        }

                        ColumnLayout {
                            spacing: 4
                            Text { text: qsTr("Modo"); color: T.muted; font.family: T.fontFamily; font.pixelSize: 11 }
                            ComboBox {
                                id: modeField
                                Layout.preferredWidth: 220
                                model: [
                                    { key: "repeat", label: qsTr("Bucle fijo") },
                                    { key: "until_press", label: qsTr("Hasta pulsar una tecla") },
                                    { key: "hold", label: qsTr("Mientras se mantiene") }
                                ]
                                textRole: "label"
                                Accessible.name: qsTr("Modo de reproducción")
                            }
                        }

                        ColumnLayout {
                            spacing: 4
                            Text { text: qsTr("Repeticiones"); color: T.muted; font.family: T.fontFamily; font.pixelSize: 11 }
                            SpinBox {
                                id: loopsField
                                from: 1
                                to: 255
                                value: 1
                                Accessible.name: qsTr("Repeticiones")
                            }
                        }

                        AccentButton {
                            text: qsTr("Guardar y asignar")
                            primary: true
                            enabled: backend.ready && backend.recordedEvents > 0 && !backend.recording
                            onClicked: backend.saveMacro(
                                nameField.text !== "" ? nameField.text : qsTr("Macro %1").arg(slotField.value),
                                modeField.model[modeField.currentIndex].key,
                                loopsField.value,
                                slotField.value,
                                buttonField.model[buttonField.currentIndex].key)
                        }
                    }
                }
            }

            // saved macros -------------------------------------------------
            Repeater {
                model: page.macroList()
                delegate: Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 74
                    radius: T.radius
                    color: T.surface
                    border.width: 1
                    border.color: T.border

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 14
                        Rectangle {
                            width: 34
                            height: 34
                            radius: 8
                            color: T.surfaceHigh
                            Text {
                                anchors.centerIn: parent
                                text: modelData.slot
                                color: T.accentHot
                                font.family: T.fontFamily
                                font.pixelSize: 14
                                font.weight: Font.Bold
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: modelData.name
                                color: T.text
                                font.family: T.fontFamily
                                font.pixelSize: 14
                                font.weight: Font.DemiBold
                            }
                            Text {
                                text: qsTr("%1 eventos · %2 · %3 repeticiones").arg(modelData.count).arg(page.modeLabel(modelData.mode)).arg(modelData.loops)
                                color: T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 11
                            }
                        }
                        AccentButton {
                            text: qsTr("Eliminar")
                            danger: true
                            compact: true
                            onClicked: backend.deleteMacro(modelData.slot)
                        }
                    }
                }
            }

            Card {
                visible: page.macroList().length === 0
                title: qsTr("Sin macros todavía")
                Text {
                    text: qsTr("Graba una secuencia, ponle nombre y asígnala a un botón. Los cambios se escriben como tres informes 0x09 y se confirman con ACK; si falla el checksum no se da por bueno.")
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
