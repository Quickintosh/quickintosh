cmake_minimum_required(VERSION 3.21)
project(QuickintoshRendering LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
find_package(Qt6 6.8 REQUIRED COMPONENTS Core Gui Qml Quick Network Multimedia Concurrent)
qt_standard_project_setup()
qt_add_qml_module(quickintosh_render
 URI Quickintosh.Render VERSION 1.0
 OUTPUT_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}/Quickintosh/Render
 SOURCES FramePacer.h FramePacer.cpp VideoFrameRelay.h EngineFrameSink.h MarkdownEditor.h)
set_target_properties(quickintosh_render quickintosh_renderplugin PROPERTIES INSTALL_RPATH "$ORIGIN")
target_link_libraries(quickintosh_render PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::Network Qt6::Multimedia Qt6::Concurrent)
install(TARGETS quickintosh_render quickintosh_renderplugin LIBRARY DESTINATION lib/qt-6/qml/Quickintosh/Render)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/Quickintosh/Render/qmldir
 ${CMAKE_CURRENT_BINARY_DIR}/Quickintosh/Render/quickintosh_render.qmltypes
 DESTINATION lib/qt-6/qml/Quickintosh/Render)
include(CTest)
if(BUILD_TESTING)
 qt_add_executable(markdown_editor_test MarkdownEditorTest.cpp MarkdownEditor.h)
 target_link_libraries(markdown_editor_test PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick)
 add_test(NAME markdown_editor COMMAND markdown_editor_test)
 set_tests_properties(markdown_editor PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_QUICK_BACKEND=software")
 qt_add_executable(video_frame_relay_test VideoFrameRelayTest.cpp VideoFrameRelay.h)
 target_link_libraries(video_frame_relay_test PRIVATE Qt6::Core Qt6::Qml Qt6::Multimedia)
 add_test(NAME video_frame_relay COMMAND video_frame_relay_test)
 qt_add_executable(geometry_packet_test FramePacerGeometryTest.cpp FramePacer.cpp FramePacer.h)
 target_link_libraries(geometry_packet_test PRIVATE Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::Network)
 add_test(NAME geometry_packets COMMAND geometry_packet_test)
endif()
