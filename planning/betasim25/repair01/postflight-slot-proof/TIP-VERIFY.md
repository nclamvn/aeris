# Fresh-install slot binding after the R1 failure

## TIP

R1 selected the fresh-install role at m4801. The reader had accepted a literal
m4701 and the Guardian preboot capacity check and install driver reused that
literal. R1 exited before Guardian. The earlier source review missed both
consumers.

The three-file overlay obtains the exact fresh-install case root from the
selected release plan. It checks the packaged role-plan bytes against the
selected manifest hash and joins the role, driver, duration and full case path.
The reader invokes the same helper after verifying the loaded modules. The
fixture can reach the existing capacity checks for m4801. Old and foreign
slots must fail before authority or device operations. Capacity, power, disk,
metadata and actor guards are held at the same boundaries.

## Builder verification

`slot-binding.patch` passed a read-only apply check against the frozen R1
preimages. Four tests passed in 0.518 s. They executed the reader, Guardian
preboot entry, and fresh-install entry with eight copied fixture files. They
read the role plan from the selected R1 package. The approved fresh role
reached the host power and live artifact boundary fixtures. m4701, m4802,
r860, and a same-name path outside the case root were refused. Digest drift,
role drift, and the existing budget, metadata, artifact, power and disk
refusals were exercised. The fixture directory was removed.

The overlay is a standalone proposal. Runtime qualification remains
NOT_CHECKED. No candidate, source seal, Guardian, AVD, Android, SITL or
registry publication was created by this verification.
