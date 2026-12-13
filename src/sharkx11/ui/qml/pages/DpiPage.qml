import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

    function stageColor(index) {
        return T.hexFromArray(T.value(backend.draft, "dpi.stages." + index + ".color", [255, 255, 255]))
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
                title: qsTr("DPI")
                subtitle: qsTr("Seis etapas reales, de 50 a 22000 DPI. Los cambios se escriben en el informe 0x04 y se comprueban por lectura.")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.applySectionNow("dpi")
            }

            Card {
                title: backend.ready ? qsTr("Etapa activa") : qsTr("Etapa seleccionada")
                subtitle: qsTr("El botón DPI del ratón recorre las etapas activas.")
                RowLayout {
                    spacing: 8
                    Repeater {
                        model: 6
                        AccentButton {
                            text: qsTr("Etapa %1").arg(index + 1)
                            primary: T.value(backend.draft, "dpi.active", 2) === index + 1
                            compact: true
                            onClicked: backend.edit("dpi.active", index + 1)
                        }
                    }
                }
            }

            Repeater {
                model: 6
                delegate: Card {
                    title: qsTr("Etapa %1").arg(index + 1)
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16

                        Text {
                            text: T.value(backend.draft, "dpi.stages." + index + ".dpi", 800) + " DPI"
                            color: T.text
                            font.family: T.fontFamily
                            font.pixelSize: 22
                            font.weight: Font.Bold
                            Layout.preferredWidth: 150
                        }

                        ValueSlider {
                            Layout.fillWidth: true
                            label: qsTr("Sensibilidad")
                            from: 50
                            to: 22000
                            stepSize: 50
                            value: T.value(backend.draft, "dpi.stages." + index + ".dpi", 800)
                            suffix: " DPI"
                            onMoved: function (value) { backend.edit("dpi.stages." + index + ".dpi", value) }
                        }

                        ColorButton {
                            label: qsTr("Color")
                            color: page.stageColor(index)
                            onPicked: function (color) { backend.edit("dpi.stages." + index + ".color", T.arrayFromHex(T.rgbString(color))) }
                        }

                        ToggleSwitch {
                            checked: T.value(backend.draft, "dpi.stages." + index + ".enabled", true)
                            onToggled: backend.edit("dpi.stages." + index + ".enabled", checked)
                            Accessible.name: qsTr("Activar etapa %1").arg(index + 1)
                        }
                    }
                }
            }

            Card {
                title: qsTr("Comportamiento del sensor")
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 28
                    ColumnLayout {
                        spacing: 4
                        Text { text: qsTr("Angle snap"); color: T.textSoft; font.family: T.fontFamily; font.pixelSize: 13 }
                        ToggleSwitch {
                            checked: T.value(backend.draft, "dpi.angle_snap", false)
                            onToggled: backend.edit("dpi.angle_snap", checked)
                            Accessible.name: qsTr("Angle snap")
                        }
                    }
                    ColumnLayout {
                        spacing: 4
                        Text { text: qsTr("Ripple control"); color: T.textSoft; font.family: T.fontFamily; font.pixelSize: 13 }
                        ToggleSwitch {
                            checked: T.value(backend.draft, "dpi.ripple", true)
                            onToggled: backend.edit("dpi.ripple", checked)
                            Accessible.name: qsTr("Ripple control")
                        }
                    }
                    Item { Layout.fillWidth: true }
                    AccentButton {
                        text: qsTr("Forzar reescritura completa")
                        compact: true
                        enabled: backend.ready && !backend.busy
                        onClicked: backend.applyAllNow(true)
                    }
                }
                Text {
                    text: qsTr("Por encima de 20000 DPI el sensor comparte un código entre dos pasos de 100; el valor más alto es el que se guarda.")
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
