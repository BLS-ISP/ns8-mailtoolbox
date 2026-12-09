#
# Copyright (C) 2026 BLS-ISP
# SPDX-License-Identifier: GPL-3.0-or-later
#

*** Settings ***
Library     SSHLibrary
Resource    api.resource
Resource    ldap_providers.resource

*** Variables ***
${user_domain_ldap}    ldap.dom.test

*** Test Cases ***
Install OpenLDAP account provider
    [Tags]    udom    add
    Configure LDAP user domain

Install NS8 Mail server dependency
    [Tags]    module
    ${output}    ${rc} =    Execute Command    add-module mail 1
    ...    return_rc=True
    Should Be Equal As Integers    ${rc}    0
    &{parsed} =    Evaluate    ${output}
    Set Global Variable    ${MID}    ${parsed.module_id}

Configure NS8 Mail server with OpenLDAP user domain
    Run task    module/${MID}/configure-module
    ...    {"hostname":"mail.domain.test","user_domain":"${user_domain_ldap}","mail_domain":"domain.test"}
    ${mb_out} =    Run task    module/${MID}/list-user-mailboxes    {}
    Should Not Be Empty    ${mb_out['user_mailboxes']}
