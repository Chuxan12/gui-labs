import QtQuick 2.0
import QtQuick.Window 2.3

import "."

Window {
    visible: true
    width: 900
    height: 700
    minimumWidth: 440
    minimumHeight: 340
    title: "Paint!"
    color: "#eeeeee"

    Rectangle {
        id: tools
        width: parent.width
        height: 172
        color: "#545454"

        property color paintColor: "#33B5E5"
        property int thickness: 1

        Column {
            spacing: 6
            anchors.centerIn: parent

            Row {
                spacing: 4
                anchors.horizontalCenter: parent.horizontalCenter

                Repeater {
                    model: ["#33B5E5", "#99CC00", "#FFBB33", "#FF4444"]

                    Square {
                        active: tools.paintColor === color
                        color: modelData
                        onClicked: tools.paintColor = color
                    }
                }
            }

            Row {
                spacing: 4
                anchors.horizontalCenter: parent.horizontalCenter

                Repeater {
                    model: [1, 2, 3, 4, 5]

                    Circle {
                        active: tools.thickness === thickness
                        thickness: modelData
                        onClicked: tools.thickness = thickness
                    }
                }
            }

            Text {
                width: tools.width - 24
                text: _backend ? _backend.status : ""
                color: "white"
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
            }
        }
    }

    Canvas {
        id: canvas
        objectName: "drawingCanvas"
        anchors {
            left: parent.left
            right: parent.right
            top: tools.bottom
            bottom: parent.bottom
            margins: 8
        }

        property var lines: []
        property int paintedLineCount: 0
        property bool redrawAll: true
        readonly property bool snapshotReady: available && !redrawAll
        signal drawingChanged()

        function queueLine(x1, y1, x2, y2) {
            lines.push({
                x1: x1,
                y1: y1,
                x2: x2,
                y2: y2,
                color: tools.paintColor.toString(),
                width: tools.thickness
            })
            requestPaint()
        }

        function requestRedraw() {
            redrawAll = true
            requestPaint()
        }

        onCanvasSizeChanged: requestRedraw()
        onAvailableChanged: {
            if (available)
                requestRedraw()
        }

        onPaint: {
            var hasNewLines = paintedLineCount < lines.length
            if (!redrawAll && !hasNewLines)
                return

            var ctx = getContext("2d")
            ctx.lineCap = "round"

            var firstLine = paintedLineCount
            if (redrawAll) {
                // Canvas создаёт новый буфер при изменении размера.
                ctx.fillStyle = "white"
                ctx.fillRect(0, 0, canvasSize.width, canvasSize.height)
                firstLine = 0
            }

            for (var i = firstLine; i < lines.length; i++) {
                var line = lines[i]
                ctx.beginPath()

                if (line.x1 === line.x2 && line.y1 === line.y2) {
                    ctx.fillStyle = line.color
                    ctx.arc(line.x1, line.y1, line.width / 2, 0, 2 * Math.PI)
                    ctx.fill()
                } else {
                    ctx.strokeStyle = line.color
                    ctx.lineWidth = line.width
                    ctx.moveTo(line.x1, line.y1)
                    ctx.lineTo(line.x2, line.y2)
                    ctx.stroke()
                }
            }

            paintedLineCount = lines.length
            redrawAll = false
            if (hasNewLines)
                drawingChanged()
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.CrossCursor

            property real lastX
            property real lastY

            function extendStroke(x, y) {
                if (x === lastX && y === lastY)
                    return

                canvas.queueLine(lastX, lastY, x, y)
                lastX = x
                lastY = y
            }

            onPressed: function(mouse) {
                lastX = mouse.x
                lastY = mouse.y
                canvas.queueLine(lastX, lastY, lastX, lastY)
            }

            onPositionChanged: function(mouse) {
                if (pressed)
                    extendStroke(mouse.x, mouse.y)
            }

            onReleased: function(mouse) {
                extendStroke(mouse.x, mouse.y)
            }
        }
    }
}
