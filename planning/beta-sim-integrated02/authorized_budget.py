"""Consolidate whole-milestone funds; no arithmetic implies actor permission."""
import json,shutil
from pathlib import Path
AREA=Path(__file__).resolve().parent

def main():
 decision=json.loads((AREA/'authorization.json').read_bytes())
 cut=json.loads((AREA/'model-qualification.json').read_bytes())
 life=json.loads((AREA/'lifecycle-proof.json').read_bytes())
 assert cut['candidateSHA256']==life['candidateDraftSHA256']
 # One preactor-rejected version has been charged in retainedCampaigns; this
 # source is version two. A final repair gets the full already-approved52KiB.
 remaining_versions=1
 artifact=cut['artifactProjectedBytes']+remaining_versions*52*1024
 # The current inspector includes one148KiB envelope. Retain a conservative
 # reservation for the other two authorized envelopes, even though v0 ran none.
 metadata=cut['metadataProjectedBytes']+2*148*1024+32*1024
 checks={'artifact':artifact<=decision['artifactCapBytes'],
   'metadata':metadata<=decision['metadataCapBytes'],
   'guardian':life['guardianGeneralNeedBytes']<=life['guardianGeneralRemainingBytes'],
   'campaign':life['campaignNeedBytes']<=life['campaignRemainingBytes'],
   'disk':shutil.disk_usage(AREA).free>=cut['diskRequiredBytes'],
   'normalControl':life['maximumNormalSupervisorControlLogicalBytes']<=life['supervisorControlCapBytes']}
 result={'status':'WHOLE_FORECAST_FITS_PENDING_QUALIFICATION'if all(checks.values())else'REFUSED',
   'candidateDraftSHA256':cut['candidateSHA256'],'checks':checks,
   'artifactProjectedBytesIncludingOneFinalVersionAndReserve':artifact,'artifactCapBytes':decision['artifactCapBytes'],
   'artifactReserveBytes':decision['artifactReserveBytes'],
   'metadataProjectedBytesIncludingAllThreeDiagnosticEnvelopesAndSupervisor32KiB':metadata,
   'metadataCapBytes':decision['metadataCapBytes'],'diagnosticMaximumBytes':decision['diagnosticMaximumBytes'],
   'roleCount':15,'maximumVersions':3,'remainingSoftwareRepairVersions':1,
   'automaticRetry':False,'actorAdmission':False,'sealedQualificationRequired':True,
   'fundingLineage':cut['lineage'],'guardChanges':False}
 (AREA/'budget-authorized.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
