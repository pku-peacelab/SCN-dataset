function MskSet_final = removeOverlaps_nonMaxSuppressionTMP(MskSetITEM,optCell)
    IoU_Thr = optCell.cellidentification.IoU_Thr;
    
%     [sortValue,sortIndex] = sort(MskSetITEM_INDEX,'descend');
%     MskSet = zeros(size(MskSetITEM));
%     for i=1:size(MskSet,3)
%         MskSet(:,:,i) = MskSetITEM(:,:,sortIndex(i,1));
%     end
%     MskSet_INDEX = sortValue;
    MskSet = MskSetITEM;
    
    %% Obtain Overlaps Matrix
    D = overlapMatrix(MskSet,MskSet);
    
    %% delete Overlaps
    MskSet_Flag = ones(size(MskSet,3),1);
    Dt = D>IoU_Thr;
    for idx = 1:size(Dt,1)
        tmpDt = Dt(idx,:);
        if MskSet_Flag(idx,1)==1
            if sum(tmpDt(:))>0
                [~,del_ind] = find(tmpDt==1);
                MskSet_Flag(del_ind,1) = 0;
                Dt(:,del_ind) = 0;
            end
        elseif MskSet_Flag(idx,1)==0
            if sum(tmpDt(:))>0
                [~,del_ind] = find(tmpDt==1);
                if length(del_ind)>=2
                    MskSet_Flag(del_ind(2:end),1) = 0;
                    Dt(:,del_ind(2:end)) = 0;
                end
            end
        end
    end
    
    MskSet_final = MskSet(:,:,logical(MskSet_Flag));
end

