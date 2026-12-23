import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
Item{
 id:root
 property var configuration:({})
 readonly property var values:({providers:[stripe.checked ? 'stripe':'',polar.checked ? 'polar':'',lemon.checked ? 'lemon':'',dodo.checked ? 'dodo':'',paddle.checked ? 'paddle':'',gumroad.checked ? 'gumroad':'',shopify.checked ? 'shopify':''].filter(Boolean),credentialProvider:['stripe','polar','lemon','dodo','paddle','gumroad','shopify'][keyProvider.currentIndex],shop:shop.text,monitor:monitor.checked,convertCurrency:convert.checked,excludeFees:fees.checked,excludeTax:tax.checked,hideAmounts:hide.checked,hideWhileSharing:share.checked,goal:goal.text,currency:currency.text})
 implicitHeight:form.implicitHeight+24
 onConfigurationChanged:{stripe.checked=(configuration.providers || ['stripe']).includes('stripe');polar.checked=(configuration.providers || []).includes('polar');lemon.checked=(configuration.providers || []).includes('lemon');dodo.checked=(configuration.providers || []).includes('dodo');paddle.checked=(configuration.providers || []).includes('paddle');gumroad.checked=(configuration.providers || []).includes('gumroad');shopify.checked=(configuration.providers || []).includes('shopify');shop.text=configuration.shop || '';monitor.checked=configuration.monitor===true;convert.checked=configuration.convertCurrency===true;fees.checked=configuration.excludeFees===true;tax.checked=configuration.excludeTax===true;hide.checked=configuration.hideAmounts===true;share.checked=configuration.hideWhileSharing!==false;goal.text=configuration.goal || '';currency.text=configuration.currency || 'USD'}
 component SalesToggle:CheckBox{
  id:toggle;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;leftPadding:26;rightPadding:4;implicitHeight:28
  indicator:Rectangle{width:18;height:18;x:0;anchors.verticalCenter:parent.verticalCenter;radius:4;color:toggle.checked ? '#0a84ff':'#2b2b30';border.width:toggle.checked ? 0:1;border.color:'#55555a'
   ShelfIcon{visible:toggle.checked;anchors.centerIn:parent;size:11;icon:'check';color:'white'}
  }
  contentItem:Text{text:toggle.text;font:toggle.font;color:ShelfStyle.primary;verticalAlignment:Text.AlignVCenter}
 }
 Rectangle{anchors.fill:parent;radius:ShelfStyle.cardRadius;color:'#e6202024';z:-1}
 ColumnLayout{id:form;x:12;y:12;width:Math.max(0,root.width-24);spacing:8
  Text{text:I18n.tr('Connected providers');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold}
  Flow{Layout.fillWidth:true;spacing:10
   SalesToggle{id:stripe;text:'Stripe';checked:true;palette.text:ShelfStyle.primary}
   SalesToggle{id:polar;text:'Polar';palette.text:ShelfStyle.primary}
   SalesToggle{id:lemon;text:'Lemon Squeezy';palette.text:ShelfStyle.primary}
   SalesToggle{id:dodo;text:'Dodo';palette.text:ShelfStyle.primary}
   SalesToggle{id:paddle;text:'Paddle';palette.text:ShelfStyle.primary}
   SalesToggle{id:gumroad;text:'Gumroad';palette.text:ShelfStyle.primary}
   SalesToggle{id:shopify;text:'Shopify';palette.text:ShelfStyle.primary}
  }
  RowLayout{Layout.fillWidth:true
   Text{text:I18n.tr('This key belongs to');Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
   ShelfChoice{id:keyProvider;Layout.preferredWidth:160;model:['Stripe','Polar','Lemon Squeezy','Dodo','Paddle','Gumroad','Shopify']}
  }
  TextField{id:shop;visible:shopify.checked || keyProvider.currentIndex===6;Layout.fillWidth:true;placeholderText:'store.myshopify.com';color:ShelfStyle.primary;placeholderTextColor:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
  Text{Layout.fillWidth:true;text:I18n.tr('Save each provider key separately, then enable the providers to include. Blank keys keep saved credentials. Use read-only keys.');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;wrapMode:Text.WordWrap}
  SalesToggle{id:monitor;objectName:'sales-monitor-toggle';text:I18n.tr('Monitor new sales and show daily total');palette.text:ShelfStyle.primary}
  SalesToggle{id:convert;text:I18n.tr('Convert to goal currency with reference rates');palette.text:ShelfStyle.primary}
  SalesToggle{id:fees;text:I18n.tr('Subtract known processing fees');palette.text:ShelfStyle.primary}
  SalesToggle{id:tax;text:I18n.tr('Subtract known tax');palette.text:ShelfStyle.primary}
  SalesToggle{id:hide;text:I18n.tr('Hide amounts');palette.text:ShelfStyle.primary}
  SalesToggle{id:share;text:I18n.tr('Hide amounts during screen sharing');checked:true;palette.text:ShelfStyle.primary}
  RowLayout{Layout.fillWidth:true
   Text{text:I18n.tr('Daily goal');Layout.fillWidth:true;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
   TextField{id:goal;Layout.preferredWidth:120;placeholderText:'0';color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;placeholderTextColor:ShelfStyle.secondary;background:Rectangle{radius:8;color:'#2b2b30'}}
   TextField{id:currency;Layout.preferredWidth:70;text:'USD';maximumLength:3;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;background:Rectangle{radius:8;color:'#2b2b30'}}
  }
  Text{Layout.fillWidth:true;text:I18n.tr('Without conversion, currencies remain separate. Conversion uses dated public reference rates, not settlement rates. Missing tax, fees and unsupported currencies are never guessed.');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;wrapMode:Text.WordWrap}
 }
}
