import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import "../theme/Theme.js" as T

Item {
    id: page

    property var actions: [
        { key: "off", label: qsTr("Desactivado") },
        { key: "left", label: qsTr("Clic izquierdo") },
        { key: "right", label: qsTr("Clic derecho") },
        { key: "middle", label: qsTr("Clic medio") },
        { key: "forward", label: qsTr("Adelante") },
        { key: "back", label: qsTr("Atrás") },
        { key: "double_click", label: qsTr("Doble clic") },
        { key: "fire", label: qsTr("Botón de fuego") },
        { key: "scroll_up", label: qsTr("Rueda arriba") },
        { key: "scroll_down", label: qsTr("Rueda abajo") },
        { key: "dpi_cycle", label: qsTr("Ciclo DPI") },
        { key: "dpi_up", label: qsTr("Subir DPI") },
        { key: "dpi_down", label: qsTr("Bajar DPI") },
        { key: "easy_aim", label: qsTr("Apuntar fácil") },
        { key: "volume_up", label: qsTr("Volumen +") },
        { key: "volume_down", label: qsTr("Volumen −") },
        { key: "mute", label: qsTr("Silencio") },
        { key: "play_pause", label: qsTr("Reproducir/Pausa") },
        { key: "next_track", label: qsTr("Pista siguiente") },
        { key: "prev_track", label: qsTr("Pista anterior") },
        { key: "browser_back", label: qsTr("Atrás (navegador)") },
        { key: "browser_forward", label: qsTr("Adelante (navegador)") },
        { key: "browser_home", label: qsTr("Inicio (navegador)") },
        { key: "browser_refresh", label: qsTr("Recargar") },
        { key: "calculator", label: qsTr("Calculadora") },
        { key: "email", label: qsTr("Correo") },
        { key: "__shortcut", label: qsTr("Asignar un atajo…") },
        { key: "__macro", label: qsTr("Seleccionar una macro…") }
    ]

    property var buttons: [
        { name: "left", slot: 0, label: qsTr("Botón izquierdo"), glyph: "1" },
        { name: "right", slot: 1, label: qsTr("Botón derecho"), glyph: "2" },
        { name: "middle", slot: 2, label: qsTr("Rueda"), glyph: "3" },
        { name: "forward", slot: 6, label: qsTr("Adelante"), glyph: "4" },
        { name: "back", slot: 7, label: qsTr("Atrás"), glyph: "5" }
    ]

    property var keyNames: ["a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x","y","z",
        "0","1","2","3","4","5","6","7","8","9","enter","esc","tab","space","backspace","delete","home","end","pageup","pagedown",
        "left","right","up","down","f1","f2","f3","f4","f5","f6","f7","f8","f9","f10","f11","f12"]
    property var keyUsages: [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29,
        30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 43, 44, 42, 76, 74, 77, 75, 78, 80, 79, 82, 81,
        58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69]

    function actionValue(slot) {
        var value = T.value(backend.draft, "buttons." + slot, "off")
        return value
    }

    function actionKind(slot) {
        var value = page.actionValue(slot)
        if (typeof value === "string") return value
        if (Array.isArray(value) && value.length > 0) return value[0] === "key" ? "__shortcut" : "__macro"
        return "off"
    }

    function actionLabelText(slot) {
        var value = page.actionValue(slot)
        if (typeof value === "string") {
            for (var i = 0; i < actions.length; i++) if (actions[i].key === value) return actions[i].label
            return value
        }
        if (Array.isArray(value) && value[0] === "key") {
            var names = []
            if (value[1] & 1) names.push("Ctrl")
            if (value[1] & 2) names.push("Shift")
            if (value[1] & 4) names.push("Alt")
            if (value[1] & 8) names.push("Win")
            var idx = page.keyUsages.indexOf(value[2])
            names.push(idx >= 0 ? page.keyNames[idx] : ("0x" + value[2].toString(16)))
            return names.join("+")
        }
        if (Array.isArray(value) && value[0] === "macro") return qsTr("Macro %1").arg(value[1])
        return String(value)
    }

    function actionIndex(slot) {
        var kind = page.actionKind(slot)
        for (var i = 0; i < actions.length; i++) if (actions[i].key === kind) return i
        return 0
    }

    function shortcutAction() {
        var mods = (dialogCtrl.checked ? 1 : 0) + (dialogShift.checked ? 2 : 0) + (dialogAlt.checked ? 4 : 0) + (dialogWin.checked ? 8 : 0)
        var index = dialogKey.currentIndex
        return ["key", mods, page.keyUsages[index]]
    }

    function macroIds() {
        var macros = T.value(backend.draft, "macros", {})
        var ids = []
        for (var key in macros) ids.push(parseInt(key, 10))
        ids.sort(function (a, b) { return a - b })
        return ids
    }

    property int editingSlot: 0
    property bool editingShortcut: true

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
            spacing: 12

            PageHeader {
                title: qsTr("Botones")
                subtitle: qsTr("Los cinco botones que el X11 permite reasignar. El clic izquierdo siempre debe existir.")
                applyEnabled: backend.ready
                applying: backend.busy
                onApply: backend.applySectionNow("buttons")
            }

            Repeater {
                model: page.buttons
                delegate: Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 72
                    radius: T.radius
                    color: T.surface
                    border.width: 1
                    border.color: T.border

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 16
                        spacing: 14

                        Rectangle {
                            width: 32
                            height: 32
                            radius: 16
                            color: T.surfaceHigh
                            Text {
                                anchors.centerIn: parent
                                text: modelData.glyph
                                color: T.accentHot
                                font.family: T.fontFamily
                                font.pixelSize: 13
                                font.weight: Font.Bold
                            }
                        }

                        ColumnLayout {
                            Layout.preferredWidth: 190
                            spacing: 2
                            Text {
                                text: modelData.label
                                color: T.text
                                font.family: T.fontFamily
                                font.pixelSize: 14
                                font.weight: Font.DemiBold
                            }
                            Text {
                                text: qsTr("Ranura %1").arg(modelData.slot + 1)
                                color: T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 10
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: page.actionLabelText(modelData.slot)
                                color: T.textSoft
                                font.family: T.fontFamily
                                font.pixelSize: 13
                            }
                            Text {
                                text: page.actionKind(modelData.slot) === "__shortcut" ? qsTr("Atajo de teclado")
                                    : page.actionKind(modelData.slot) === "__macro" ? qsTr("Macro onboard")
                                    : qsTr("Acción del firmware")
                                color: T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 10
                            }
                        }

                        ComboBox {
                            Layout.preferredWidth: 250
                            model: page.actions
                            textRole: "label"
                            enabled: modelData.name !== "left"
                            currentIndex: page.actionIndex(modelData.slot)
                            activeFocusOnTab: true
                            Accessible.name: modelData.label
                            onActivated: function (index) {
                                var key = page.actions[index].key
                                page.editingSlot = modelData.slot
                                if (key === "__shortcut") {
                                    page.editingShortcut = true
                                    shortcutDialog.open()
                                } else if (key === "__macro") {
                                    page.editingShortcut = false
                                    macroDialog.open()
                                } else {
                                    backend.edit("buttons." + modelData.slot, key)
                                }
                            }
                        }
                    }
                }
            }

            Card {
                title: qsTr("Sin lectura de vuelta")
                Text {
                    text: qsTr("El ratón no devuelve el mapa de botones. SharkX11 guarda el último mapa en tu perfil local y ofrece «Forzar reescritura completa» para volver a enviarlo todo si el ratón se quedó con un estado antiguo.")
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
                AccentButton {
                    text: qsTr("Forzar reescritura completa")
                    compact: true
                    enabled: backend.ready && !backend.busy
                    onClicked: backend.applyAllNow(true)
                }
            }
        }
    }

    Dialog {
        id: shortcutDialog
        title: qsTr("Asignar un atajo")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok | Dialog.Cancel
        width: 420

        ColumnLayout {
            anchors.fill: parent
            spacing: 12
            Text { text: qsTr("Modificadores"); color: T.muted; font.family: T.fontFamily; font.pixelSize: 12 }
            RowLayout {
                spacing: 14
                CheckBox { id: dialogCtrl; text: "Ctrl"; font.family: T.fontFamily }
                CheckBox { id: dialogShift; text: "Shift"; font.family: T.fontFamily }
                CheckBox { id: dialogAlt; text: "Alt"; font.family: T.fontFamily }
                CheckBox { id: dialogWin; text: "Win"; font.family: T.fontFamily }
            }
            ComboBox {
                id: dialogKey
                Layout.fillWidth: true
                model: page.keyNames
                currentIndex: 18
                Accessible.name: qsTr("Tecla")
            }
        }
        onAccepted: backend.edit("buttons." + page.editingSlot, page.shortcutAction())
    }

    Dialog {
        id: macroDialog
        title: qsTr("Seleccionar una macro")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok | Dialog.Cancel
        width: 420

        ColumnLayout {
            anchors.fill: parent
            spacing: 12
            Text {
                text: page.macroIds().length === 0 ? qsTr("Todavía no hay macros. Créala en la página Macros.") : qsTr("Macro que se ejecutará al pulsar este botón:")
                color: T.muted
                font.family: T.fontFamily
                font.pixelSize: 12
                wrapMode: Text.WordWrap
                Layout.fillWidth: true
            }
            ComboBox {
                id: macroPicker
                Layout.fillWidth: true
                model: page.macroIds()
                enabled: page.macroIds().length > 0
                Accessible.name: qsTr("Macro")
            }
        }
        onAccepted: {
            if (page.macroIds().length > 0)
                backend.edit("buttons." + page.editingSlot, ["macro", macroPicker.currentValue])
        }
    }
}
