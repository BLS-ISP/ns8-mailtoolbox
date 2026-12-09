#
# Copyright (C) 2026 BLS-ISP
# SPDX-License-Identifier: GPL-3.0-or-later
#

*** Settings ***

*** Variables ***
${ADMIN_USER}            admin
${ADMIN_PASSWORD}        Nethesis,1234
${toolbox_module_id}     ${EMPTY}

*** Keywords ***
Login to cluster-admin
    New Page    https://${NODE_ADDR}/cluster-admin/
    Fill Text    text="Username"    ${ADMIN_USER}
    Click    button >> text="Continue"
    Fill Text    text="Password"    ${ADMIN_PASSWORD}
    Click    button >> text="Log in"
    Wait For Elements State    css=#main-content    visible    timeout=15s

*** Test Cases ***
Take Cockpit UI screenshots
    [Tags]    ui
    Import Library    Browser
    New Browser    chromium    headless=True
    New Context    ignoreHTTPSErrors=True
    Login to cluster-admin

    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${toolbox_module_id}
    Wait For Elements State    iframe >>> h2 >> text="Status"    visible    timeout=15s
    Sleep    3s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/1._Status.png

    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${toolbox_module_id}?page=mailboxes
    Wait For Elements State    iframe >>> h2    visible    timeout=15s
    Sleep    3s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/2._Mailboxes.png

    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${toolbox_module_id}?page=connectors
    Wait For Elements State    iframe >>> h2    visible    timeout=15s
    Sleep    3s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/3._Connectors.png

    Go To    https://${NODE_ADDR}/cluster-admin/#/apps/${toolbox_module_id}?page=settings
    Wait For Elements State    iframe >>> h2 >> text="Settings"    visible    timeout=15s
    Sleep    3s
    Take Screenshot    filename=${OUTPUT DIR}/browser/screenshot/4._Settings.png

    Close Browser
