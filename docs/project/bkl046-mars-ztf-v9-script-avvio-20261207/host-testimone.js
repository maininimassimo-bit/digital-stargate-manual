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
                return false;
            }
        },
        runtime: {
            remainsIsolated(){throw Error("INVALID_FIXTURE_PROGRESS");}
        }
    };
}
