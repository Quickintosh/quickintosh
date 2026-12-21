    // Dimensions are logical pixels. Keep the registry as the authority for
    // allowed presets, including variant-specific and extended sizes.
    function resizeLimits(entry) {
        const kind = WidgetRegistry.resolve(entry)
        const sizes = WidgetRegistry.sizesOf(kind.type, kind.variant)
        let minW = Infinity, minH = Infinity, maxW = 0, maxH = 0
        for (const size of sizes) {
            const d = root.sizeOf(size)
            minW = Math.min(minW, d.w)
            minH = Math.min(minH, d.h)
            maxW = Math.max(maxW, d.w)
            maxH = Math.max(maxH, d.h)
        }
        if (kind.type === "musicsticker") minW = minH = 180
        maxW = Math.min(Math.floor(maxW * 1.5), Math.max(1, root.areaWidth - root.widgetLeft))
        maxH = Math.min(Math.floor(maxH * 1.5), Math.max(1, root.areaHeight))
        return {minW:Math.min(minW,maxW), minH:Math.min(minH,maxH), maxW, maxH}
    }

    function boundedSize(limits, width, height) {
        return {
            w:Math.max(limits.minW, Math.min(limits.maxW, Math.round(width))),
            h:Math.max(limits.minH, Math.min(limits.maxH, Math.round(height)))
        }
    }

    function desktopSize(entry) {
        const d = root.sizeOf(entry)
        if (typeof entry !== "object") return d
        return root.boundedSize(root.resizeLimits(entry), d.w, d.h)
    }

    function resizeWidgetTo(id, width, height, free, left, top) {
        const list = root.listOf("desktop"), i = root.indexOfId(list,id)
        if (i < 0 || list[i].locked || !Number.isFinite(width) || !Number.isFinite(height)) return false
        const entry = list[i]
        const d = root.boundedSize(root.resizeLimits(entry), width, height)
        const x = root.widgetX(Math.round(left ?? entry.x), d.w)
        const y = root.widgetY(Math.round(top ?? entry.y), d.h)
        const overlap = (free && root.allowCtrlFreePlacement) || !!entry.freePosition
        if (!overlap && root.collides(list,id,x,y,d.w,d.h)) return false
        list[i] = Object.assign({},entry,{x,y,customWidth:d.w,customHeight:d.h,freePosition:overlap})
        root.setList("desktop",list)
        return true
    }
