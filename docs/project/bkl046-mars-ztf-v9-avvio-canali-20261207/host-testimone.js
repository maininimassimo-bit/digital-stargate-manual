"use strict";

function makeBkl046ZtfNativeHost(root,library) {
    return {
        library: {},
        parent: {
            assertCurrentAdmission(scope) {
                fixtureAdmissionChecks++;
                return fixtureAdmission && scope.reservation===fixtureReservation;
            },
            assertPinnedInputs() {
                fixtureInputChecks++;
                return fixtureInputs;
            }
        },
        artifactIO: {readPin(){throw Error("INVALID_FIXTURE_READ");},writeOnce(){throw Error("INVALID_FIXTURE_WRITE");}},
        runtime: {
            remainsIsolated(){fixtureRuntimeChecks++;return false;}
        }
    };
}
