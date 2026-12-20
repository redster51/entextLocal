import QtQuick

Item {
    id: root
    property var pal: app.palette
    property var src: source

    implicitWidth: pal.rangeWidth
    implicitHeight: 100
    property string dragHandle: ""

    function lineCount() {
        return Math.max(1, src.lineCount)
    }

    function lineBounds() {
        var total = lineCount()
        var start = Math.min(Math.max(1, src.rangeStart), total)
        var end = src.rangeEnd <= 0 ? total : Math.min(Math.max(src.rangeEnd, start), total)
        return [start, end]
    }

    function lineForY(y) {
        var total = lineCount()
        var fraction = Math.min(1.0, Math.max(0.0, y / Math.max(1, height)))
        return Math.min(total, 1 + Math.floor(fraction * total))
    }

    Connections {
        target: src
        function onRangeChanged() { canvas.requestPaint() }
        function onLineCountChanged() { canvas.requestPaint() }
    }
    Connections {
        target: app
        function onPaletteChanged() { canvas.requestPaint() }
    }

    Canvas {
        id: canvas
        anchors.fill: parent
        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            if (canvas.height < 4) return
            var total = root.lineCount()
            var bounds = root.lineBounds()
            var startFraction = (bounds[0] - 1) / total
            var endFraction = bounds[1] / total
            var trackX = Math.max(1, Math.floor(root.width / 2))
            ctx.strokeStyle = root.pal.border
            ctx.lineWidth = root.pal.rangeTrack
            ctx.beginPath()
            ctx.moveTo(trackX, 0)
            ctx.lineTo(trackX, root.height)
            ctx.stroke()
            if (endFraction > startFraction) {
                ctx.fillStyle = root.pal.accent_soft2
                var left = Math.max(0, trackX - root.pal.rangeSpan)
                var right = Math.min(root.width, trackX + root.pal.rangeSpan)
                var top = startFraction * root.height
                var bottom = endFraction * root.height
                ctx.fillRect(left, top, Math.max(1, right - left), Math.max(1, bottom - top))
            }
            ctx.fillStyle = root.pal.accent
            ctx.strokeStyle = root.pal.border
            ctx.lineWidth = 1
            var handleH = root.pal.rangeHandle
            for (var i = 0; i < 2; i++) {
                var y = (i === 0 ? startFraction : endFraction) * root.height
                ctx.fillRect(0, y - handleH / 2, Math.max(1, root.width - 1), handleH)
                ctx.strokeRect(0, y - handleH / 2, Math.max(1, root.width - 1), handleH)
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.SizeVerCursor
        onPressed: function(mouse) {
            var bounds = root.lineBounds()
            var line = root.lineForY(mouse.y)
            root.dragHandle = Math.abs(line - bounds[0]) <= Math.abs(line - bounds[1]) ? "start" : "end"
            root.preview(mouse.y)
        }
        onPositionChanged: function(mouse) {
            if (pressed) root.preview(mouse.y)
        }
        onReleased: function(mouse) {
            if (root.dragHandle !== "") {
                root.dragHandle = ""
                var bounds = root.lineBounds()
                var endValue = bounds[1] >= root.lineCount() ? 0 : bounds[1]
                root.src.rangeCommit(bounds[0], endValue)
            }
        }
        onDoubleClicked: function(mouse) {
            root.src.rangeReset()
        }
    }

    function preview(y) {
        if (dragHandle === "") return
        var total = lineCount()
        var bounds = lineBounds()
        var line = lineForY(y)
        if (dragHandle === "start") {
            var newStart = Math.max(1, Math.min(line, bounds[1]))
            var endValue = bounds[1] >= total ? 0 : bounds[1]
            src.rangePreview(newStart, endValue, line)
        } else {
            var newEnd = line >= total ? 0 : Math.max(line, bounds[0])
            src.rangePreview(bounds[0], newEnd, line)
        }
    }
}