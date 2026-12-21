pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// The catalogue is still untrusted. Use only names and existing local artwork.
Column {
    id:sample
    required property var page
    readonly property var entry:page.preview
    readonly property var games:page.flow.artForSource(entry)
    readonly property real unit:Math.min(page.unit,width/440,page.height/(page.narrow?770:645))
    spacing:Math.round(17*unit)
    component Caption:Text {
        textFormat:Text.PlainText
        elide:Text.ElideRight
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(19*sample.unit)
        color:"#e7eaf4"
    }
    Caption {
        text:I18n.tr("Catalogue preview")
        font.weight:Font.DemiBold
        font.pixelSize:Math.round(24*sample.unit)
        width:parent.width
        color:"white"
    }
    Row {
        spacing:15*sample.unit
        Repeater {
            model:sample.games
            GameArt {
                id:tile
                required property var modelData
                width:Math.max(0,Math.min(225*sample.unit,(sample.width-30*sample.unit)/3))
                height:width*9/16
                game:modelData
                Caption {
                    visible:!tile.labeled
                    anchors.centerIn:parent
                    width:tile.width*.88
                    horizontalAlignment:Text.AlignHCenter
                    font.pixelSize:Math.round(16*sample.unit)
                    maximumLineCount:2
                    wrapMode:Text.Wrap
                    text:tile.modelData.name
                }
            }
        }
    }
    Repeater {
        model:[{name:I18n.tr("Direct links"),count:sample.entry?.direct},
               {name:I18n.tr("Magnet links"),count:sample.entry?.peers},
               {name:I18n.tr("Skipped entries"),count:sample.entry?.skipped}].filter(item=>item.count>0)
        Item {
            required property var modelData
            width:sample.width
            height:35*sample.unit
            Caption {width:parent.width*.78;text:parent.modelData.name}
            Caption {anchors.right:parent.right;text:parent.modelData.count;font.weight:Font.DemiBold}
        }
    }
}
