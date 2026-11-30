rule Hacktool_Mimikatz_SafetyKatz_Rubeus {
    meta:
        description = "Common credential dumping and Kerberos attack tools"
        author = "Omnissiah"
    strings:
        $s1 = "mimikatz" nocase
        $s2 = "sekurlsa" nocase
        $s3 = "SafetyKatz" nocase
        $s4 = "Rubeus" nocase
        $s5 = "kerberoast" nocase
        $s6 = "lsadump" nocase
    condition:
        any of them
}
