import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

    property var modes: [
        { key: "off", label: qsTr("Apagado"), glyph: "○", hint: qsTr("LED apagado") },
        { key: "static", label: qsTr("Estático"), glyph: "●", hint: qsTr("Color fijo") },
        { key: "breathing", label: qsTr("Respiración"), glyph: "◐", hint: qsTr("Pulso suave") },
        { key: "neon", label: qsTr("Neón"), glyph: "✧", hint: qsTr("Arcoíris con fundido") },
        { key: "color_breathing", label: qsTr("Respiración de color"), glyph: "❂", hint: qsTr("Ciclo de colores") },
        { key: "static_dpi", label: qsTr("Color estático"), glyph: "◉", hint: qsTr("Color de la etapa DPI") },
        { key: "breathing_dpi", label: qsTr("Respiración mixta"), glyph: "❍", hint: qsTr("Pulso del color de etapa") }
    ]

    function modeLabel(key) {
        for (var i = 0; i < modes.length; i++) if (modes[i].key === key) return modes[i].label
        return key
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
                title: qsTr("Iluminación")
                subtitle: qsTr("Siete modos del X11. El firmware exige enviar antes el bloque de DPI; la app lo hace automáticamente.")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.applySectionNow("lighting")
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 4
                columnSpacing: 12
                rowSpacing: 12

                Repeater {
                    model: page.modes
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 108
                        radius: T.radius
                        color: T.value(backend.draft, "lighting.mode", "off") === modelData.key ? T.accentSoft : T.surface
                        border.width: activeFocus ? 2 : 1
                        border.color: activeFocus ? T.accentHot : (T.value(backend.draft, "lighting.mode", "off") === modelData.key ? T.withAlpha(T.accent, 0.6) : T.border)
                        activeFocusOnTab: true
                        Accessible.name: modelData.label
                        Accessible.role: Accessible.RadioButton
                        Accessible.checked: T.value(backend.draft, "lighting.mode", "off") === modelData.key
                        Keys.onSpacePressed: backend.edit("lighting.mode", modelData.key)
                        Keys.onReturnPressed: backend.edit("lighting.mode", modelData.key)

                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: backend.edit("lighting.mode", modelData.key)
                        }

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 4
                            Text {
                                text: modelData.glyph
                                color: T.value(backend.draft, "lighting.mode", "off") === modelData.key ? T.accentHot : T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 22
                            }
                            Text {
                                text: modelData.label
                                color: T.text
                                font.family: T.fontFamily
                                font.pixelSize: 13
                                font.weight: Font.DemiBold
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }
                            Text {
                                text: modelData.hint
                                color: T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 10
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }
                        }
                    }
                }
            }

            Card {
                title: qsTr("Color y movimiento")
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 28

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        ValueSlider {
                            Layout.fillWidth: true
                            label: qsTr("Brillo")
                            from: 1
                            to: 8
                            value: T.value(backend.draft, "lighting.brightness", 8)
                            enabledControl: ["static", "static_dpi"].indexOf(T.value(backend.draft, "lighting.mode", "off")) >= 0
                            hint: qsTr("Solo se envía en los modos Estático y Color estático; el resto usa el valor del firmware.")
                            onMoved: function (value) { backend.edit("lighting.brightness", value) }
                        }
                        ValueSlider {
                            Layout.fillWidth: true
                            label: qsTr("Velocidad de respiración")
                            from: 4
                            to: 8
                            value: T.value(backend.draft, "lighting.speed", 6)
                            onMoved: function (value) { backend.edit("lighting.speed", value) }
                        }
                    }

                    Rectangle {
                        Layout.preferredWidth: 220
                        Layout.preferredHeight: 236
                        radius: T.radius
                        color: T.surfaceAlt
                        border.width: 1
                        border.color: T.border

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 16
                            spacing: 10
                            Text {
                                text: qsTr("Color global")
                                color: T.textSoft
                                font.family: T.fontFamily
                                font.pixelSize: 13
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 54
                                radius: T.radiusSmall
                                color: T.hexFromArray(T.value(backend.draft, "lighting.color", [0, 255, 0]))
                                border.width: 1
                                border.color: T.withAlpha("#000000", 0.3)
                            }
                            ColorButton {
                                label: ""
                                color: T.hexFromArray(T.value(backend.draft, "lighting.color", [0, 255, 0]))
                                onPicked: function (color) { backend.edit("lighting.color", T.arrayFromHex(T.rgbString(color))) }
                            }
                            Text {
                                text: backend.ready
                                      ? qsTr("Modo actual: %1").arg(page.modeLabel(T.value(backend.draft, "lighting.mode", "off")))
                                      : qsTr("Modo seleccionado: %1").arg(page.modeLabel(T.value(backend.draft, "lighting.mode", "off")))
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

            Card {
                title: qsTr("Sobre el read-back")
                Text {
                    text: qsTr("El firmware guarda el modo, el color, el brillo, la velocidad y los temporizadores. SharkX11 lee el informe 0x05 después de escribir y compara los valores; si algo no coincide, la operación falla.")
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
