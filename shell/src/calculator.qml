//@ pragma AppId org.quickintosh.Calculator
import QtQuick
import Quickshell
import qs.components
ShellRoot {
 CalculatorApp {
  id:calculator
  Component.onCompleted:{calculator.open();const action=Quickshell.env('QUICKINTOSH_CALCULATOR_ACTION');if(action)calculator.execute(action)}
 }
}
