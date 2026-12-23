import qs.components as Tahoe
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
Item{
 id:root
 property var configuration:({})
 readonly property var values:({inputRate:inputRate.text,outputRate:outputRate.text,monthlyPlan:monthly.text,currency:currency.text,notifyReceipt:notify.checked,receiptTime:receiptTime.text})
 implicitHeight:form.implicitHeight+24
 onConfigurationChanged:{inputRate.text=configuration.inputRate || '';outputRate.text=configuration.outputRate || '';monthly.text=configuration.monthlyPlan || '';currency.text=configuration.currency || 'USD';notify.checked=configuration.notifyReceipt===true;receiptTime.text=configuration.receiptTime || '21:00'}
 component PriceField:TextField{color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;leftPadding:10;rightPadding:10;background:Rectangle{radius:8;color:'#2b2b30'}}
 component FieldLabel:Text{color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;Layout.fillWidth:true;wrapMode:Text.WordWrap}
 Rectangle{anchors.fill:parent;radius:ShelfStyle.cardRadius;color:'#e6202024';z:-1}
 ColumnLayout{id:form;x:12;y:12;width:Math.max(0,root.width-24);spacing:12
  Text{Layout.fillWidth:true;text:I18n.tr('Optional cost comparison');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold}
  Text{Layout.fillWidth:true;text:I18n.tr('Enter your blended rates per million recorded tokens. This is a simple estimate, not an invoice. Leave blank to show counters only.');wrapMode:Text.WordWrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
  RowLayout{Layout.fillWidth:true;FieldLabel{text:I18n.tr('Input rate / million')} PriceField{id:inputRate;objectName:'ai-input-rate';Layout.preferredWidth:130;placeholderText:'0.00'}}
  RowLayout{Layout.fillWidth:true;FieldLabel{text:I18n.tr('Output rate / million')} PriceField{id:outputRate;objectName:'ai-output-rate';Layout.preferredWidth:130;placeholderText:'0.00'}}
  RowLayout{Layout.fillWidth:true;FieldLabel{text:I18n.tr('Monthly plan price')} PriceField{id:monthly;objectName:'ai-monthly-price';Layout.preferredWidth:130;placeholderText:I18n.tr('Optional')}}
  RowLayout{Layout.fillWidth:true;FieldLabel{text:I18n.tr('Currency')} PriceField{id:currency;Layout.preferredWidth:130;text:'USD';maximumLength:3}}
  RowLayout{Layout.fillWidth:true;FieldLabel{text:I18n.tr('Daily receipt in the island')} Tahoe.TahoeSwitch{id:notify;objectName:'ai-notify-receipt'}}
  RowLayout{visible:notify.checked;Layout.fillWidth:true;FieldLabel{text:I18n.tr('Local time (24-hour)')} PriceField{id:receiptTime;Layout.preferredWidth:130;text:'21:00';maximumLength:5}}
  Text{Layout.fillWidth:true;text:I18n.tr('The daily card appears once, at or after this time while the session is unlocked. It does not open a panel or take keyboard focus. Receipts and prices stay on this computer.');wrapMode:Text.WordWrap;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
 }
}
