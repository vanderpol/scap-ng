# Proposed SCAP-NG reference

Generated from proposed JSON Schemas; 0.4.1 remains current. Field-description coverage does not establish complete scanner contracts.

Field-route totals count Object, Item and Require contexts, including reused meanings. Unique description owners are reported separately. Shared gaps count exact named-schema nodes, including repeated conditional constraints; they are not a count of distinct missing language features.

| Measure | Count |
| --- | ---: |
| capabilities | 105 |
| fully field documented | 103 |
| partial capabilities | 2 |
| fields discovered | 1884 |
| fields documented | 1876 |
| missing capability descriptions | 8 |
| unresolved native contracts | 104 |
| shared description gaps | 155 |
| capability pages | 105 |
| shared pages | 36 |
| advanced pages | 141 |
| description owners | 2260 |
| duplicate text groups | 176 |
| capability unique description owners | 803 |
| preserved semantic holds | 5 |
| preserved withheld definitions | 1 |
| shared fields discovered | 3194 |
| shared fields documented | 3039 |
| shared basic fields discovered | 1596 |
| shared basic fields documented | 1522 |

## [aix](platforms/aix.md)

- [aix.fileset](capabilities/aix.fileset.md): 11/11 field routes; see capability contract status.
- [aix.fix](capabilities/aix.fix.md): 11/11 field routes; see capability contract status.

## [asa](platforms/asa.md)

- [asa.line](capabilities/asa.line.md): 7/7 field routes; see capability contract status.
- [asa.version](capabilities/asa.version.md): 10/10 field routes; see capability contract status.

## [esx](platforms/esx.md)

- [esx.host_account](capabilities/esx.host_account.md): 13/13 field routes; see capability contract status.
- [esx.host_advancedsetting](capabilities/esx.host_advancedsetting.md): 7/7 field routes; see capability contract status.
- [esx.host_service](capabilities/esx.host_service.md): 13/13 field routes; see capability contract status.
- [esx.host_vib](capabilities/esx.host_vib.md): 13/13 field routes; see capability contract status.

## [file](platforms/file.md)

- [file.hash](capabilities/file.hash.md): 19/19 field routes; see capability contract status.

## [independent](platforms/independent.md)

- [independent.environmentvariable](capabilities/independent.environmentvariable.md): 10/10 field routes; see capability contract status.
- [independent.family](capabilities/independent.family.md): 4/4 field routes; see capability contract status.
- [independent.shellcommand](capabilities/independent.shellcommand.md): 21/21 field routes; see capability contract status.
- [independent.sql](capabilities/independent.sql.md): 19/19 field routes; see capability contract status.
- [independent.textfilecontent](capabilities/independent.textfilecontent.md): 28/28 field routes; see capability contract status.
- [independent.unknown](capabilities/independent.unknown.md): 2/2 field routes; see capability contract status.
- [independent.xmlfilecontent](capabilities/independent.xmlfilecontent.md): 20/20 field routes; see capability contract status.
- [independent.yamlfilecontent](capabilities/independent.yamlfilecontent.md): 22/22 field routes; see capability contract status.

## [ios](platforms/ios.md)

- [ios.bgpneighbor](capabilities/ios.bgpneighbor.md): 7/7 field routes; see capability contract status.
- [ios.global](capabilities/ios.global.md): 5/5 field routes; see capability contract status.
- [ios.interface](capabilities/ios.interface.md): 41/41 field routes; see capability contract status.
- [ios.line](capabilities/ios.line.md): 7/7 field routes; see capability contract status.
- [ios.routingprotocolauthintf](capabilities/ios.routingprotocolauthintf.md): 16/16 field routes; see capability contract status.
- [ios.section](capabilities/ios.section.md): 9/9 field routes; see capability contract status.
- [ios.snmpcommunity](capabilities/ios.snmpcommunity.md): 13/13 field routes; see capability contract status.
- [ios.snmpgroup](capabilities/ios.snmpgroup.md): 19/19 field routes; see capability contract status.
- [ios.snmphost](capabilities/ios.snmphost.md): 13/13 field routes; see capability contract status.
- [ios.snmpuser](capabilities/ios.snmpuser.md): 17/17 field routes; see capability contract status.
- [ios.version55](capabilities/ios.version55.md): 18/18 field routes; see capability contract status.

## [iosxe](platforms/iosxe.md)

- [iosxe.bgpneighbor](capabilities/iosxe.bgpneighbor.md): 7/7 field routes; see capability contract status.
- [iosxe.global](capabilities/iosxe.global.md): 5/5 field routes; see capability contract status.
- [iosxe.interface](capabilities/iosxe.interface.md): 41/41 field routes; see capability contract status.
- [iosxe.line](capabilities/iosxe.line.md): 7/7 field routes; see capability contract status.
- [iosxe.routingprotocolauthintf](capabilities/iosxe.routingprotocolauthintf.md): 16/16 field routes; see capability contract status.
- [iosxe.section](capabilities/iosxe.section.md): 9/9 field routes; see capability contract status.
- [iosxe.snmpcommunity](capabilities/iosxe.snmpcommunity.md): 13/13 field routes; see capability contract status.
- [iosxe.snmpgroup](capabilities/iosxe.snmpgroup.md): 19/19 field routes; see capability contract status.
- [iosxe.snmphost](capabilities/iosxe.snmphost.md): 13/13 field routes; see capability contract status.
- [iosxe.snmpuser](capabilities/iosxe.snmpuser.md): 17/17 field routes; see capability contract status.
- [iosxe.version](capabilities/iosxe.version.md): 12/12 field routes; see capability contract status.

## [junos](platforms/junos.md)

- [junos.show](capabilities/junos.show.md): 7/7 field routes; see capability contract status.

## [linux](platforms/linux.md)

- [linux.apparmorstatus](capabilities/linux.apparmorstatus.md): 16/16 field routes; see capability contract status.
- [linux.dpkginfo](capabilities/linux.dpkginfo.md): 16/16 field routes; see capability contract status.
- [linux.inetlisteningservers](capabilities/linux.inetlisteningservers.md): 25/25 field routes; see capability contract status.
- [linux.kernelmodule](capabilities/linux.kernelmodule.md): 9/9 field routes; see capability contract status.
- [linux.partition](capabilities/linux.partition.md): 24/24 field routes; see capability contract status.
- [linux.rpminfo](capabilities/linux.rpminfo.md): 22/22 field routes; see capability contract status.
- [linux.rpmverifyfile](capabilities/linux.rpmverifyfile.md): 61/61 field routes; see capability contract status.
- [linux.rpmverifypackage](capabilities/linux.rpmverifypackage.md): 25/25 field routes; see capability contract status.
- [linux.selinuxboolean](capabilities/linux.selinuxboolean.md): 10/10 field routes; see capability contract status.
- [linux.selinuxsecuritycontext](capabilities/linux.selinuxsecuritycontext.md): 39/39 field routes; see capability contract status.
- [linux.sestatus](capabilities/linux.sestatus.md): 12/12 field routes; see capability contract status.
- [linux.systemdunitdependency](capabilities/linux.systemdunitdependency.md): 8/8 field routes; see capability contract status.
- [linux.systemdunitproperty](capabilities/linux.systemdunitproperty.md): 11/11 field routes; see capability contract status.

## [macos](platforms/macos.md)

- [macos.accountinfo](capabilities/macos.accountinfo.md): 19/19 field routes; see capability contract status.
- [macos.authorizationdb](capabilities/macos.authorizationdb.md): 10/10 field routes; see capability contract status.
- [macos.disabledservice](capabilities/macos.disabledservice.md): 6/6 field routes; see capability contract status.
- [macos.diskinfo](capabilities/macos.diskinfo.md): 27/27 field routes; see capability contract status.
- [macos.filevault](capabilities/macos.filevault.md): 4/4 field routes; see capability contract status.
- [macos.firmwarepassword](capabilities/macos.firmwarepassword.md): 4/4 field routes; see capability contract status.
- [macos.gatekeeper](capabilities/macos.gatekeeper.md): 8/8 field routes; see capability contract status.
- [macos.installhistory](capabilities/macos.installhistory.md): 11/11 field routes; see capability contract status.
- [macos.keychain](capabilities/macos.keychain.md): 9/9 field routes; see capability contract status.
- [macos.launchd](capabilities/macos.launchd.md): 9/9 field routes; see capability contract status.
- [macos.nvram](capabilities/macos.nvram.md): 7/7 field routes; see capability contract status.
- [macos.plist](capabilities/macos.plist.md): 13/13 field routes; see capability contract status.
- [macos.profiles](capabilities/macos.profiles.md): 6/6 field routes; see capability contract status.
- [macos.pwpolicy](capabilities/macos.pwpolicy.md): 19/19 field routes; see capability contract status.
- [macos.softwareupdate](capabilities/macos.softwareupdate.md): 6/6 field routes; see capability contract status.
- [macos.systemprofiler](capabilities/macos.systemprofiler.md): 10/10 field routes; see capability contract status.
- [macos.systemsetup](capabilities/macos.systemsetup.md): 40/40 field routes; see capability contract status.

## [panos](platforms/panos.md)

- [panos.config](capabilities/panos.config.md): 7/7 field routes; see capability contract status.
- [panos.version](capabilities/panos.version.md): 14/14 field routes; see capability contract status.

## [solaris](platforms/solaris.md)

- [solaris.package.ips](capabilities/solaris.package.ips.md): 24/24 field routes; see capability contract status.
- [solaris.package](capabilities/solaris.package.md): 15/15 field routes; see capability contract status.
- [solaris.smf](capabilities/solaris.smf.md): 17/17 field routes; see capability contract status.
- [solaris.smfproperty](capabilities/solaris.smfproperty.md): 15/15 field routes; see capability contract status.

## [unix](platforms/unix.md)

- [unix.file](capabilities/unix.file.md): 56/56 field routes; see capability contract status.
- [unix.interface](capabilities/unix.interface.md): 18/18 field routes; see capability contract status.
- [unix.password](capabilities/unix.password.md): 20/20 field routes; see capability contract status.
- [unix.process](capabilities/unix.process.md): 34/34 field routes; see capability contract status.
- [unix.shadow](capabilities/unix.shadow.md): 24/24 field routes; see capability contract status.
- [unix.sshd](capabilities/unix.sshd.md): 10/10 field routes; see capability contract status.
- [unix.symlink](capabilities/unix.symlink.md): 7/7 field routes; see capability contract status.
- [unix.sysctl](capabilities/unix.sysctl.md): 7/7 field routes; see capability contract status.
- [unix.uname](capabilities/unix.uname.md): 14/14 field routes; see capability contract status.

## [variable](platforms/variable.md)

- [variable.value](capabilities/variable.value.md): 4/4 field routes; see capability contract status.

## [windows](platforms/windows.md)

- [windows.appcmd](capabilities/windows.appcmd.md): 13/13 field routes; see capability contract status.
- [windows.appcmdlistconfig](capabilities/windows.appcmdlistconfig.md): 16/16 field routes; see capability contract status.
- [windows.auditeventpolicysubcategories](capabilities/windows.auditeventpolicysubcategories.md): 122/122 field routes; see capability contract status.
- [windows.cmdlet](capabilities/windows.cmdlet.md): 25/25 field routes; see capability contract status.
- [windows.file](capabilities/windows.file.md): 48/48 field routes; see capability contract status.
- [windows.fileeffectiverights](capabilities/windows.fileeffectiverights.md): 59/59 field routes; see capability contract status.
- [windows.group_sid](capabilities/windows.group_sid.md): 15/15 field routes; see capability contract status.
- [windows.lockoutpolicy](capabilities/windows.lockoutpolicy.md): 10/10 field routes; see capability contract status.
- [windows.ntuser](capabilities/windows.ntuser.md): 37/39 field routes; see capability contract status.
- [windows.passwordpolicy](capabilities/windows.passwordpolicy.md): 16/16 field routes; see capability contract status.
- [windows.registry](capabilities/windows.registry.md): 22/22 field routes; see capability contract status.
- [windows.regkeyeffectiverights](capabilities/windows.regkeyeffectiverights.md): 46/52 field routes; see capability contract status.
- [windows.service](capabilities/windows.service.md): 28/28 field routes; see capability contract status.
- [windows.sid](capabilities/windows.sid.md): 11/11 field routes; see capability contract status.
- [windows.sid_sid](capabilities/windows.sid_sid.md): 11/11 field routes; see capability contract status.
- [windows.user_sid](capabilities/windows.user_sid.md): 21/21 field routes; see capability contract status.
- [windows.userright](capabilities/windows.userright.md): 9/9 field routes; see capability contract status.
- [windows.wmi.query](capabilities/windows.wmi.query.md): 10/10 field routes; see capability contract status.
- [windows.wuaupdatesearcher](capabilities/windows.wuaupdatesearcher.md): 24/24 field routes; see capability contract status.

## Shared grammar

- [applicability.schema](shared/applicability.md)
- [assessment-language.schema](shared/assessment-language.md)
- [assessment-result-set.schema](shared/assessment-result-set.md)
- [assessment-result.schema](shared/assessment-result.md)
- [assessment.schema](shared/assessment.md)
- [benchmark-result.schema](shared/benchmark-result.md)
- [benchmark.schema](shared/benchmark.md)
- [capability-common.schema](shared/capability-common.md)
- [collected-item.schema](shared/collected-item.md)
- [collection-result.schema](shared/collection-result.md)
- [cpe-identity.schema](shared/cpe-identity.md)
- [entity-result.schema](shared/entity-result.md)
- [expression-invocation.schema](shared/expression-invocation.md)
- [expression-result.schema](shared/expression-result.md)
- [expression.schema](shared/expression.md)
- [field-result.schema](shared/field-result.md)
- [item-materialization.schema](shared/item-materialization.md)
- [item-report.schema](shared/item-report.md)
- [manual-assessment-result.schema](shared/manual-assessment-result.md)
- [manual-assessment.schema](shared/manual-assessment.md)
- [native-selector.schema](shared/native-selector.md)
- [organizational-input.schema](shared/organizational-input.md)
- [package-manifest.schema](shared/package-manifest.md)
- [reported-elements.schema](shared/reported-elements.md)
- [require-result.schema](shared/require-result.md)
- [result-package-manifest.schema](shared/result-package-manifest.md)
- [result-types.schema](shared/result-types.md)
- [rule-result.schema](shared/rule-result.md)
- [rule.schema](shared/rule.md)
- [scan-result.schema](shared/scan-result.md)
- [state-result.schema](shared/state-result.md)
- [tailoring.schema](shared/tailoring.md)
- [test-result.schema](shared/test-result.md)
- [variable-expression.schema](shared/variable-expression.md)
- [variable-function-expression.schema](shared/variable-function-expression.md)
- [variable-result.schema](shared/variable-result.md)
