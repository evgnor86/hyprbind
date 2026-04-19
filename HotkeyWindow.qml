import QtQuick 2.15
import QtQuick.Window 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Shapes 1.15

Window {
    id: root
    width: 400
    height: 200
    title: "Hyprland Hotkeys"
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
    color: "transparent"
    visible: true

    property var bindings: bindingsModel ? bindingsModel : []
    property string gruvboxBg: "#282828"
    property string gruvboxFg: "#ebdbb2"
    property string gruvboxRed: "#cc241d"
    property string gruvboxGreen: "#98971a"
    property string gruvboxYellow: "#d79921"
    property string gruvboxBlue: "#458588"
    property string gruvboxPurple: "#b16286"
    property string gruvboxAqua: "#689d6a"
    property string gruvboxGray: "#a89984"

    // Цвета для разных типов биндингов
    property var typeColors: ({
        "bind": gruvboxAqua,
        "bindel": gruvboxBlue,
        "bindl": gruvboxBlue, // объединены с bindel
        "bindm": gruvboxPurple,
        "gesture": gruvboxGreen,
        "hyprexpo-gesture": gruvboxRed
    })

    // Системная цветовая схема окна (используем системные цвета)
    SystemPalette { id: systemPalette; colorGroup: SystemPalette.Active }

    Rectangle {
        id: background
        anchors.fill: parent
        color: systemPalette.window
        border.width: 1
        border.color: systemPalette.mid

        // Внутренний контейнер с темой gruvbox dark
        Rectangle {
            id: contentContainer
            anchors.fill: parent
            color: gruvboxBg

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                // spacing: 4

                // Заголовок
                Rectangle {
                    id: titleBar
                    Layout.fillWidth: true
                    Layout.preferredHeight: 60
                    color: gruvboxBg

                    Column {
                        anchors.centerIn: parent
                        spacing: 2

                        Label {
                            text: "Hyprland Keyboard Shortcuts"
                            color: gruvboxFg
                            font: appFont
                            horizontalAlignment: Text.AlignHCenter
                        }

                        Label {
                            text: sourceInfo ? sourceInfo : "No source files"
                            color: gruvboxGray
                            font.family: appFont.family
                            font.pixelSize: appFont.pixelSize * 0.8
                            horizontalAlignment: Text.AlignHCenter
                        }
                    }
                }

                // Список горячих клавиш с прокруткой
                ScrollView {
                    id: scrollView
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true

                    ScrollBar.vertical: null

                    ListView {
                        id: listView
                        model: bindings
                        spacing: 8
                        delegate: Rectangle {
                            width: listView.width
                            height: modelData.isSeparator ? 12 : 30
                            color: "transparent"
                            property bool isSeparator: modelData.isSeparator ? true : false

                            Row {
                                anchors.fill: parent
                                // anchors.margins: 4
                                // spacing: 12
                                visible: !parent.isSeparator

                                // Левая колонка: клавиши с рамками (20% ширины)
                                Item {
                                    width: parent.width * 0.2
                                    height: parent.height

                                    Row {
                                        id: keyPartsRow
                                        spacing: 8
                                        property var parts: modelData.keyCombo.split(' + ')
                                        property string bindType: modelData.bindType
                                        anchors.left: parent.left
                                        anchors.verticalCenter: parent.verticalCenter

                                        Repeater {
                                            model: keyPartsRow.parts
                                            delegate: Rectangle {
                                                height: 30
                                                width: Math.max(keyLabel.implicitWidth + 8, 36)
                                                color: "transparent"
                                                border.width: 1
                                                border.color: root.typeColors[keyPartsRow.bindType] ? root.typeColors[keyPartsRow.bindType] : gruvboxAqua
                                                radius: 4

                                                Label {
                                                    id: keyLabel
                                                    anchors.centerIn: parent
                                                    text: modelData
                                                    color: root.typeColors[keyPartsRow.bindType] ? root.typeColors[keyPartsRow.bindType] : gruvboxAqua
                                                    horizontalAlignment: Text.AlignHCenter
                                                    font: appFont
                                                }
                                            }
                                        }

                                    }
                                }

                                // Правая колонка: действие (80% ширины)
                                Item {
                                    width: parent.width * 0.8
                                    height: parent.height

                                    Label {
                                        anchors.fill: parent
                                        anchors.leftMargin: 8
                                        text: modelData.action
                                        color: root.typeColors[modelData.bindType] ? root.typeColors[modelData.bindType] : gruvboxAqua
                                        wrapMode: Text.WordWrap
                                        verticalAlignment: Text.AlignVCenter
                                        font: appFont
                                    }
                                }
                            }
                        }

                        // Заглушка, если нет биндингов
                        Label {
                            anchors.centerIn: parent
                            text: "No keyboard bindings found"
                            visible: listView.count === 0
                            color: gruvboxFg
                            font: appFont
                        }
                    }
                }

                // Строка состояния
                Label {
                    id: statusLabel
                    Layout.fillWidth: true
                    Layout.preferredHeight: 20
                    text: "Press ESC or click outside to close, Press Ctrl+S to overwrite source file"
                    horizontalAlignment: Text.AlignHCenter
                    color: gruvboxGray
                    font: appFont
                }
            }
        }
    }

    // Обработка нажатия ESC
    Shortcut {
        sequence: "Escape"
        onActivated: root.close()
    }

    // Обработка сохранения по Ctrl+S
    Shortcut {
        sequence: "Ctrl+S"
        onActivated: {
            if (saveHandler && rawBindingsForSave) {
                saveHandler.saveBindings(rawBindingsForSave)
                console.log("Bindings saved")
            } else {
                console.error("Save handler or bindings not available")
            }
        }
    }

}