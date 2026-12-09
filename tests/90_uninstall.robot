#
# Copyright (C) 2026 BLS-ISP
# SPDX-License-Identifier: GPL-3.0-or-later
#

*** Settings ***
Library     SSHLibrary
Resource    api.resource
Resource    ldap_providers.resource

*** Variables ***
${MID}                  ${EMPTY}
${toolbox_module_id}    ${EMPTY}

*** Test Cases ***
Remove mail-toolbox module cleanly
    [Tags]    module    remove
    ${rc} =    Execute Command    remove-module --no-preserve ${toolbox_module_id}
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0

Remove NS8 Mail server dependency
    [Tags]    module    remove
    ${rc} =    Execute Command    remove-module --no-preserve ${MID}
    ...    return_rc=True    return_stdout=False
    Should Be Equal As Integers    ${rc}    0

Remove OpenLDAP account provider
    [Tags]    udom    remove
    Remove LDAP user domain
