function D = overlapMatrix(M1,M2)
    N1 = size(M1,3);
    N2 = size(M2,3);

    M1 = single(reshape(M1,[],N1));
    M2 = single(reshape(M2,[],N2));

    A1 = M1'*M1; a1 = repmat(diag(A1),1,N2);
    A2 = M2'*M2; a2 = repmat(diag(A2)',N1,1);

    intersectMat = M1'*M2;
    unionMat = a1 + a2 - intersectMat;
    D0 = intersectMat./unionMat;
    D = triu(D0,1);
end

