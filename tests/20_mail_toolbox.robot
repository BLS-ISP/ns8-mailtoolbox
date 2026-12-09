#
# Copyright (C) 2026 BLS-ISP
# SPDX-License-Identifier: GPL-3.0-or-later
#

*** Settings ***
Library     Collections
Library     SSHLibrary
Resource    api.resource

*** Variables ***
${SCENARIO}    install

*** Test Cases ***
Install mail-toolbox module
    ${image} =    Set Variable If    '${SCENARIO}' == 'update'    mail-toolbox    ${IMAGE_URL}
    ${output}    ${rc} =    Execute Command    add-module ${image} 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}    0
    &{parsed} =    Evaluate    ${output}
    Set Global Variable    ${toolbox_module_id}    ${parsed.module_id}

Retrieve initial get-configuration and discover mail server UUID
    FOR    ${i}    IN RANGE    30
        ${cfg} =    Run task    module/${toolbox_module_id}/get-configuration    {}
        ${count} =    Get Length    ${cfg['available_mail_servers']}
        IF    ${count} > 0
            Exit For Loop
        END
        Sleep    2s
    END
    Should Not Be Empty    ${cfg['available_mail_servers']}
    Set Suite Variable    ${mail_module_uuid}    ${cfg['available_mail_servers'][0]['module_uuid']}
    Should Not Be Empty    ${mail_module_uuid}

Configure mail-toolbox coupled to NS8 Mail
    Run task    module/${toolbox_module_id}/configure-module
    ...    {"mail_module_uuid":"${mail_module_uuid}","portal_enabled":true,"portal_hostname":"toolbox.domain.test","lets_encrypt":false,"http2https":false,"allowed_groups":["g1"],"milter_enabled":true,"digest_enabled":true,"digest_time":"07:30","timezone":"Europe/Berlin","admin_alert_email":"u1@domain.test","portal_tracking_enabled":true}

Verify mail-toolbox survives in-place update scenario
    Skip If    '${SCENARIO}' != 'update'    Scenario is ${SCENARIO}, skipping update-module step
    ${rc} =    Execute Command
    ...    api-cli run update-module --data '{"force":true,"module_url":"${IMAGE_URL}","instances":["${toolbox_module_id}"]}'
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0

Verify get-configuration reflects persisted settings
    ${cfg} =    Run task    module/${toolbox_module_id}/get-configuration    {}
    Should Be True    ${cfg['configured']}
    Should Be Equal    ${cfg['mail_module_uuid']}    ${mail_module_uuid}
    Should Be Equal    ${cfg['portal_hostname']}    toolbox.domain.test
    Should Be True    ${cfg['milter_enabled']}

Verify list-mailboxes, list-signatures, list-connectors, list-quarantine, get-templates, and list-audit-log
    ${mbs} =    Run task    module/${toolbox_module_id}/list-mailboxes    {"force_refresh":true}
    Should Not Be Empty    ${mbs['mailboxes']}

    ${sigs} =    Run task    module/${toolbox_module_id}/list-signatures    {}
    Dictionary Should Contain Key    ${sigs}    signatures

    ${conns} =    Run task    module/${toolbox_module_id}/list-connectors    {"force_refresh":true}
    Dictionary Should Contain Key    ${conns}    connectors

    ${quar} =    Run task    module/${toolbox_module_id}/list-quarantine    {"force_refresh":true}
    Dictionary Should Contain Key    ${quar}    items

    ${tpls} =    Run task    module/${toolbox_module_id}/get-templates    {}
    Should Not Be Empty    ${tpls['templates']}

    ${audit} =    Run task    module/${toolbox_module_id}/list-audit-log    {}
    Dictionary Should Contain Key    ${audit}    entries

Verify Secretariat Web Portal route responds via Traefik
    ${rc} =    Execute Command    curl -fsSL -H 'Host: toolbox.domain.test' http://127.0.0.1/ >/dev/null
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0
