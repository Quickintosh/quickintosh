import QtQuick
import QtQuick.Layouts
import qs.components
import qs.ui.topbar.notch.dashboard

ColumnLayout {
    id: root
    property Component profileModule
    spacing: 8

    RowLayout {
        Layout.fillWidth: true
        spacing: 8

        NotchTabBar {
            id: tabBar
            Layout.fillWidth: true
        }

        AmbientBadges {
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
        }
    }

    PageLoader {
        Layout.fillWidth: true
        Layout.fillHeight: true
        index: tabBar.currentIndex
        pages: [dashboardComp, performanceComp]
    }

    Component { id: dashboardComp;   DashboardPage { profileModule: root.profileModule } }
    Component { id: performanceComp; PerformancePage {} }
}
