import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import "components"
import "theme/Theme.js" as T

ApplicationWindow {
    id: window
    width: 1200
    height: 800
    minimumWidth: 980
    minimumHeight: 640
    visible: true
    color: T.bg
    title: qsTr("SharkX11 — Attack Shark X11")
    font.family: T.fontFamily
    Material.theme: Material.Dark
    Material.accent: T.accent
    Material.primary: T.accent
    Material.background: T.surface
    Material.foreground: T.text
    Material.elevation: 0

    property int pageIndex: 0
    property var pageDefs: []
    property string pageSource: "pages/SummaryPage.qml"

    function labelFor(key) {
        switch (key) {
        case "summary": return qsTr("Resumen")
        case "dpi": return qsTr("DPI")
        case "lighting": return qsTr("Iluminación")
        case "polling": return qsTr("Polling")
        case "buttons": return qsTr("Botones")
        case "macros": return qsTr("Macros")
        case "power": return qsTr("Energía")
        case "profiles": return qsTr("Perfiles")
        case "settings": return qsTr("Ajustes y diagnóstico")
        }
        return key
    }

    function buildPages() {
        var defs = [
            { key: "summary", glyph: "◈", source: "pages/SummaryPage.qml" },
            { key: "dpi", glyph: "◎", source: "pages/DpiPage.qml" },
            { key: "lighting", glyph: "✦", source: "pages/LightingPage.qml" },
            { key: "polling", glyph: "⟳", source: "pages/PollingPage.qml" },
            { key: "buttons", glyph: "⌘", source: "pages/ButtonsPage.qml" },
            { key: "macros", glyph: "▤", source: "pages/MacrosPage.qml" },
            { key: "power", glyph: "⏻", source: "pages/PowerPage.qml" },
            { key: "profiles", glyph: "❖", source: "pages/ProfilesPage.qml" },
            { key: "settings", glyph: "⚙", source: "pages/SettingsPage.qml" }
        ]
        for (var i = 0; i < defs.length; i++) defs[i].label = labelFor(defs[i].key)
        pageDefs = defs
        pageSource = defs[pageIndex].source
    }

    function go(index) {
        if (index < 0 || index >= pageDefs.length) return
        pageIndex = index
        pageSource = pageDefs[index].source
        pageNav.currentIndex = index
    }

    Component.onCompleted: {
        buildPages()
        pageNav.currentIndex = 0
    }

    Connections {
        target: backend
        function onStatusChanged() {
            statusText.text = backend.status
        }
        function onPageRequested(index) { window.go(index) }
        function onLanguageChanged() {
            var current = window.pageIndex
            window.pageSource = ""
            window.buildPages()
            window.pageIndex = current
            window.pageSource = window.pageDefs[current].source
        }
        function onInfoChanged() {
            if (backend.info && backend.info.model_name) {
                deviceLabel.text = backend.info.model_name + " · " + (backend.info.version || "")
                transportLabel.text = backend.info.transport || ""
            }
        }
    }

    Shortcut { sequence: "F5"; onActivated: backend.refresh() }
    Shortcut { sequence: "Ctrl+R"; onActivated: backend.refresh() }
    Shortcut { sequence: "Ctrl+Q"; onActivated: backend.quit() }
    Shortcut { sequence: "Ctrl+D"; onActivated: backend.discard() }
    Shortcut { sequence: "Ctrl+1"; onActivated: window.go(0) }
    Shortcut { sequence: "Ctrl+2"; onActivated: window.go(1) }
    Shortcut { sequence: "Ctrl+3"; onActivated: window.go(2) }
    Shortcut { sequence: "Ctrl+4"; onActivated: window.go(3) }
    Shortcut { sequence: "Ctrl+5"; onActivated: window.go(4) }
    Shortcut { sequence: "Ctrl+6"; onActivated: window.go(5) }
    Shortcut { sequence: "Ctrl+7"; onActivated: window.go(6) }
    Shortcut { sequence: "Ctrl+8"; onActivated: window.go(7) }
    Shortcut { sequence: "Ctrl+9"; onActivated: window.go(8) }

    onClosing: function (close) {
        close.accepted = false
        window.hide()
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.preferredWidth: T.navWidth
            Layout.fillHeight: true
            color: T.sidebar
            border.width: 0

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 16
                spacing: 16

                RowLayout {
                    spacing: 10
                    Image {
                        source: backend.asset("app.svg")
                        sourceSize.width: 34
                        sourceSize.height: 34
                    }
                    ColumnLayout {
                        spacing: 0
                        Text {
                            text: "SHARK<span style='color:%1'>X11</span>".arg(T.accent)
                            textFormat: Text.RichText
                            color: T.text
                            font.family: T.fontFamily
                            font.pixelSize: 19
                            font.weight: Font.Black
                            font.letterSpacing: 1.2
                        }
                        Text {
                            text: qsTr("ATTACK SHARK X11")
                            color: T.muted
                            font.family: T.fontFamily
                            font.pixelSize: 9
                            font.letterSpacing: 1.6
                        }
                    }
                }

                Rectangle { Layout.fillWidth: true; height: 1; color: T.borderSoft }

                SideButton {
                    glyph: "◈"
                    label: qsTr("Resumen")
                    checked: window.pageIndex === 0
                    onClicked: window.go(0)
                }
                SideButton {
                    glyph: "◎"
                    label: qsTr("DPI")
                    checked: window.pageIndex === 1
                    onClicked: window.go(1)
                }
                SideButton {
                    glyph: "✦"
                    label: qsTr("Iluminación")
                    checked: window.pageIndex === 2
                    onClicked: window.go(2)
                }
                SideButton {
                    glyph: "⟳"
                    label: qsTr("Polling")
                    checked: window.pageIndex === 3
                    onClicked: window.go(3)
                }
                SideButton {
                    glyph: "⌘"
                    label: qsTr("Botones")
                    checked: window.pageIndex === 4
                    onClicked: window.go(4)
                }
                SideButton {
                    glyph: "▤"
                    label: qsTr("Macros")
                    checked: window.pageIndex === 5
                    onClicked: window.go(5)
                }
                SideButton {
                    glyph: "⏻"
                    label: qsTr("Energía")
                    checked: window.pageIndex === 6
                    onClicked: window.go(6)
                }
                SideButton {
                    glyph: "❖"
                    label: qsTr("Perfiles")
                    checked: window.pageIndex === 7
                    onClicked: window.go(7)
                }
                SideButton {
                    glyph: "⚙"
                    label: qsTr("Ajustes y diagnóstico")
                    checked: window.pageIndex === 8
                    onClicked: window.go(8)
                }

                Item { Layout.fillHeight: true }

                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: batteryCard.implicitHeight + 24
                    radius: T.radius
                    color: T.surface
                    border.width: 1
                    border.color: T.border

                    ColumnLayout {
                        id: batteryCard
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            Text {
                                text: qsTr("Batería")
                                color: T.muted
                                font.family: T.fontFamily
                                font.pixelSize: 11
                                Layout.fillWidth: true
                            }
                            Text {
                                text: backend.battery >= 0 ? backend.battery + " %" : "—"
                                color: backend.battery >= 0 && backend.battery <= 20 ? T.danger : T.text
                                font.family: T.fontFamily
                                font.pixelSize: 13
                                font.weight: Font.DemiBold
                            }
                        }
                        Rectangle {
                            Layout.fillWidth: true
                            height: 6
                            radius: 3
                            color: T.surfaceHigh
                            Rectangle {
                                width: parent.width * Math.max(0, Math.min(100, backend.battery)) / 100
                                height: parent.height
                                radius: 3
                                color: backend.charging ? T.info : (backend.battery <= 20 ? T.danger : T.accent)
                            }
                        }
                        Text {
                            text: backend.charging ? qsTr("Cargando") : (backend.battery >= 0 ? qsTr("Descargando") : qsTr("Sin datos"))
                            color: backend.charging ? T.info : T.muted
                            font.family: T.fontFamily
                            font.pixelSize: 10
                        }
                    }
                }

                Text {
                    text: "v" + backend.version
                    color: T.muted
                    font.family: T.fontFamily
                    font.pixelSize: 10
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 54
                color: T.bg
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: T.pagePadding
                    anchors.rightMargin: T.pagePadding
                    spacing: 14
                    StatusPill {
                        text: backend.asleep ? qsTr("Ratón dormido") : (backend.connected ? qsTr("Conectado") : qsTr("Sin dispositivo"))
                        tone: backend.asleep ? "warning" : (backend.connected ? "success" : "error")
                    }
                    Text {
                        id: deviceLabel
                        text: backend.info && backend.info.model_name ? backend.info.model_name : ""
                        color: T.textSoft
                        font.family: T.fontFamily
                        font.pixelSize: 12
                    }
                    Text {
                        id: transportLabel
                        text: backend.info && backend.info.transport ? backend.info.transport : ""
                        color: T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 12
                    }
                    Item { Layout.fillWidth: true }
                    BusyIndicator {
                        visible: backend.busy
                        running: backend.busy
                        implicitWidth: 22
                        implicitHeight: 22
                        palette.accent: T.accent
                    }
                    AccentButton {
                        text: qsTr("Actualizar")
                        compact: true
                        enabled: !backend.busy
                        onClicked: backend.refresh()
                        Accessible.description: qsTr("Vuelve a leer el estado del ratón")
                    }
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: T.borderSoft }

            Rectangle {
                visible: !backend.connected || backend.asleep
                Layout.fillWidth: true
                Layout.leftMargin: T.pagePadding
                Layout.rightMargin: T.pagePadding
                Layout.topMargin: 12
                implicitHeight: offlineRow.implicitHeight + 24
                radius: T.radius
                color: T.withAlpha(T.warning, 0.10)
                border.width: 1
                border.color: T.withAlpha(T.warning, 0.45)

                RowLayout {
                    id: offlineRow
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 12
                    Text {
                        text: backend.asleep ? qsTr("El ratón está dormido") : qsTr("No se detecta el ratón")
                        color: T.text
                        font.family: T.fontFamily
                        font.pixelSize: 13
                        font.weight: Font.DemiBold
                    }
                    Text {
                        text: backend.asleep
                              ? qsTr("Muévelo para despertarlo. SharkX11 reintentará automáticamente el último cambio cuando vuelva a responder.")
                              : qsTr("Conecta el receptor 2.4G o el cable y mueve el ratón para despertarlo. Si acabas de instalar, revisa la regla udev.")
                        color: T.muted
                        font.family: T.fontFamily
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }
            }

            Loader {
                id: pageLoader
                Layout.fillWidth: true
                Layout.fillHeight: true
                source: window.pageSource
                onLoaded: { }
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 66
                color: T.sidebar
                border.width: 1
                border.color: T.borderSoft

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: T.pagePadding
                    anchors.rightMargin: T.pagePadding
                    spacing: 14
                    StatusPill {
                        id: statusText
                        text: backend.status
                        tone: backend.statusKind
                        Layout.fillWidth: true
                    }
                    AccentButton {
                        visible: backend.dirty
                        text: qsTr("Descartar")
                        compact: true
                        onClicked: backend.discard()
                    }
                    AccentButton {
                        text: qsTr("Aplicar todo")
                        primary: true
                        enabled: !backend.busy && backend.ready
                        onClicked: backend.applyAllNow(false)
                        Accessible.description: qsTr("Escribe todas las secciones y verifica cada lectura")
                    }
                }
            }
        }
    }

    // hidden navigation helper used by go()
    Item {
        id: pageNav
        property int currentIndex: 0
        visible: false
    }
}
