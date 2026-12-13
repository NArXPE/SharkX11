import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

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
                title: qsTr("Energía")
                subtitle: qsTr("Batería, temporizadores y debounce. Los temporizadores viajan en el informe 0x05, junto a la iluminación.")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.applySectionNow("lighting")
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 16

                Card {
                    Layout.fillWidth: true
                    title: qsTr("Batería")
                    Text {
                        text: backend.battery >= 0 ? backend.battery + " %" : "—"
                        color: backend.battery >= 0 && backend.battery <= 20 ? T.danger : T.text
                        font.family: T.fontFamily
                        font.pixelSize: 46
                        font.weight: Font.Black
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        height: 12
                        radius: 6
                        color: T.surfaceHigh
                        Rectangle {
                            width: parent.width * Math.max(0, Math.min(100, backend.battery)) / 100
                            height: parent.height
                            radius: 6
                            color: backend.charging ? T.info : (backend.battery <= 20 ? T.danger : T.accent)
                        }
                    }
                    RowLayout {
                        spacing: 8
                        StatusPill {
                            text: backend.charging ? qsTr("Cargando") : (backend.battery >= 0 ? qsTr("Descargando") : qsTr("Sin datos"))
                            tone: backend.charging ? "info" : (backend.battery >= 0 && backend.battery <= 20 ? "error" : "neutral")
                        }
                        Text {
                            text: qsTr("Avisos al 20 % y al 10 %")
                            color: T.muted
                            font.family: T.fontFamily
                            font.pixelSize: 11
                        }
                    }
                    Text {
                        text: qsTr("La batería llega por el informe de entrada 0x03 cada ~2 s. Si el ratón duerme, el porcentaje deja de actualizarse.")
                        color: T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }

                Card {
                    Layout.fillWidth: true
                    title: qsTr("Respuesta de tecla")
                    ValueSlider {
                        Layout.fillWidth: true
                        label: qsTr("Debounce")
                        from: 2
                        to: 25
                        value: T.value(backend.draft, "lighting.debounce", 4)
                        suffix: " ms"
                        hint: qsTr("Valores bajos responden antes; valores altos evitan dobles pulsaciones.")
                        onMoved: function (value) { backend.edit("lighting.debounce", value) }
                    }
                }
            }

            Card {
                title: qsTr("Temporizadores")
                subtitle: qsTr("El X11 expone dos tiempos: suspensión normal y suspensión profunda. El deep sleep del firmware no se toca.")
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 32
                    ValueSlider {
                        Layout.fillWidth: true
                        label: qsTr("Suspensión")
                        from: 1
                        to: 60
                        value: T.value(backend.draft, "lighting.sleep", 1)
                        suffix: qsTr(" min")
                        onMoved: function (value) { backend.edit("lighting.sleep", value) }
                    }
                    ValueSlider {
                        Layout.fillWidth: true
                        label: qsTr("Suspensión profunda")
                        from: 1
                        to: 60
                        value: T.value(backend.draft, "lighting.deep_sleep", 10)
                        suffix: qsTr(" min")
                        onMoved: function (value) { backend.edit("lighting.deep_sleep", value) }
                    }
                }
                Text {
                    text: qsTr("Estos valores se guardan en la memoria del ratón y se leen de vuelta en el informe 0x05 antes de confirmar el cambio.")
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }

            Card {
                title: qsTr("Buenas prácticas")
                StatusPill {
                    text: qsTr("Usa el cable para recuperar el receptor si el 2.4G deja de responder.")
                    tone: "info"
                }
                StatusPill {
                    text: qsTr("Los temporizadores demasiado cortos pueden dormir el ratón entre lecturas; SharkX11 te pedirá moverlo.")
                    tone: "warning"
                }
            }
        }
    }
}
