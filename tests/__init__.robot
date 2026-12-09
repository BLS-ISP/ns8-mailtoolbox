#
# Copyright (C) 2026 BLS-ISP
# SPDX-License-Identifier: GPL-3.0-or-later
#

*** Settings ***
Library           SSHLibrary
Suite Setup       Run Keywords
...               Connect to the node
...               AND    Wait until boot completes
...               AND    Disable offending units

*** Variables ***
${SSH_KEYFILE}    %{HOME}/.ssh/id_ecdsa

*** Keywords ***
Connect to the node
    Open Connection    ${NODE_ADDR}
    Login With Public Key    root    ${SSH_KEYFILE}

Wait until boot completes
    ${output} =    Execute Command    systemctl is-system-running --wait
    Should Be True    '${output}' == 'running' or '${output}' == 'degraded'

Disable offending units
    Execute Command    [ -x /etc/init.d/exim4 ] && /etc/init.d/exim4 stop || true
    ...    return_stdout=True
    ...    return_stderr=True
    ...    return_rc=True
