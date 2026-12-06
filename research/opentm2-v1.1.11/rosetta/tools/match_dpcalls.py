"""List the COM calls in a listing range whose vtable offsets are IDirectPlay3A methods (static helper).

Usage: python -I match_dpcalls.py LISTING LO HI

LISTING is a linear disassembly ('address mnemonic operands' per line). Every 'call dword ptr [REG + OFF]' in
[LO, HI) is printed with the IDirectPlay2/3 method at that offset (Open is 0x60, Receive 0x64, Send 0x68, ...).
It is a lead finder only: any indirect call with the same offset matches, so confirm that the object is the
DirectPlay interface (the pointer returned by DirectPlayCreate or QueryInterface). Useful for the session setup:
before Open, DPSESSIONDESC2 has dwSize 0x50, dwFlags +0x04 (0x04 MIGRATEHOST, 0x40 KEEPALIVE), dwMaxPlayers
+0x28, lpszSessionNameA +0x30, dwUser1..4 +0x40..+0x4C; Open's flags are 1 join and 2 create.
"""
import re
import sys

METHODS = ['QueryInterface', 'AddRef', 'Release', 'AddPlayerToGroup', 'Close', 'CreateGroup', 'CreatePlayer',
           'DeletePlayerFromGroup', 'DestroyGroup', 'DestroyPlayer', 'EnumGroupPlayers', 'EnumGroups',
           'EnumPlayers', 'EnumSessions', 'GetCaps', 'GetGroupData', 'GetGroupName', 'GetMessageCount',
           'GetPlayerAddress', 'GetPlayerCaps', 'GetPlayerData', 'GetPlayerName', 'GetSessionDesc', 'Initialize',
           'Open', 'Receive', 'Send', 'SetGroupData', 'SetGroupName', 'SetPlayerData', 'SetPlayerName',
           'SetSessionDesc',
           # IDirectPlay3 additions
           'AddGroupToGroup', 'CreateGroupInGroup', 'DeleteGroupFromGroup', 'EnumConnections',
           'EnumGroupsInGroup', 'GetGroupConnectionSettings', 'InitializeConnection', 'SecureOpen',
           'SendChatMessage', 'SetGroupConnectionSettings', 'StartSession', 'GetGroupFlags', 'GetGroupParent',
           'GetPlayerAccount', 'GetPlayerFlags']


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
    pat = re.compile(r"^(\w+) call dword ptr \[e\w\w \+ (0x[0-9a-f]+|\d+)\]$")
    for line in open(sys.argv[1]):
        m = pat.match(line.strip())
        if not m:
            continue
        va, off = int(m.group(1), 16), int(m.group(2), 0)
        if lo <= va < hi and off % 4 == 0 and off // 4 < len(METHODS):
            print('%s  ; IDirectPlay3A::%s?' % (line.strip(), METHODS[off // 4]))


if __name__ == '__main__':
    main()
